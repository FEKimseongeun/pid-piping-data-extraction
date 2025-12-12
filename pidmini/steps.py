# pidmini/steps.py
import os
import sys
import glob
from pathlib import Path
from typing import Dict, List

import pandas as pd
import torch

from . import cfg
from .model import load_tokenizer, load_model
from .pdf import (
    open_pdf,
    extract_text_in_rect,
    find_ref_clip,       # 기준 페이지 좌표 → 상대좌표(0~1)
    rect_from_relative,  # 상대좌표 → 각 페이지 절대좌표
    pad_rect             # (옵션) 클립에 여유 패딩
)
from .pattern_learning import post_process_with_patterns

# ---------- 공통 유틸 ----------
def _txt_files(folder: str) -> List[str]:
    return glob.glob(os.path.join(folder, "*.txt"))

def _page_index_from_source(src: str) -> int:
    stem = Path(src).stem
    return int(stem) - 1 if stem.isdigit() else -1


# ---------- STEP1: 텍스트 분류 ----------
def step1_text_classifier() -> str:
    print("\n=== STEP1: 텍스트 분류 ===")
    print(f"입력 폴더: {cfg.INPUT_FOLDER}")

    tok = load_tokenizer()
    model, device = load_model(num_labels=len(cfg.LABEL_MAP))

    buckets: Dict[str, List[Dict]] = {"EQT": [], "LINE": [], "PID_NO": [], "TEXT": []}
    stats = {v: 0 for v in cfg.LABEL_MAP.values()}

    buf_texts, buf_srcs = [], []

    def flush():
        nonlocal buf_texts, buf_srcs
        if not buf_texts:
            return
        enc = tok(
            buf_texts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=cfg.MAX_LEN
        ).to(device)
        with torch.no_grad():
            logits = model(**enc).logits
        preds = torch.argmax(logits, dim=1).cpu().tolist()
        probs = torch.softmax(logits, dim=1).cpu()

        for i, (t, s, p) in enumerate(zip(buf_texts, buf_srcs, preds)):
            lab = cfg.LABEL_MAP[p]
            rec = {"Text": t, "Source": os.path.basename(s), "Confidence": float(probs[i][p])}
            buckets[lab].append(rec)
            stats[lab] += 1

        buf_texts.clear()
        buf_srcs.clear()

    files = _txt_files(cfg.INPUT_FOLDER)
    if not files:
        print(f"[경고] '{cfg.INPUT_FOLDER}'에 .txt 없음. 빈 엑셀 생성")
        pd.ExcelWriter(cfg.STEP1_EXCEL).close()
        return cfg.STEP1_EXCEL

    print(f"발견된 txt: {len(files)}개")
    for fp in files:
        with open(fp, encoding="utf-8", errors="ignore") as f:
            for line in f:
                t = line.rstrip("\n")
                if not t or len(t.strip()) < 2:
                    continue
                buf_texts.append(t)
                buf_srcs.append(fp)
                if len(buf_texts) >= cfg.BATCH_SIZE:
                    flush()
    flush()

    os.makedirs(os.path.dirname(cfg.STEP1_EXCEL), exist_ok=True)
    with pd.ExcelWriter(cfg.STEP1_EXCEL, engine="xlsxwriter") as w:
        for name, rows in buckets.items():
            if rows:
                pd.DataFrame(rows).assign(Label=name).to_excel(w, sheet_name=name, index=False)

    print("분류 통계:", stats)
    print(f"STEP1 완료: {cfg.STEP1_EXCEL}")
    return cfg.STEP1_EXCEL


# ---------- STEP2: 기준좌표 → 모든 페이지 적용, EQT/TEXT 패스스루 ----------
def step2_add_extracted(pdf_path: str, ref_text: str, ref_page: int, input_excel: str) -> str:
    """
    1) ref_page에서 ref_text 좌표를 찾고 상대좌표(0~1)로 변환
    2) 각 페이지에서 그 좌표로 텍스트 1회 추출(캐시) 후
    3) 행의 페이지(pg_idx)에 맞춰 ExtractedText 채워넣기
       (행→pg_idx: Page열 > Source파일명 숫자 > 기본 ref_page)
    4) EQT/TEXT는 패스스루로 STEP2 결과에도 보존
    """
    print("\n=== STEP2: ExtractedText 추가 (기준좌표→모든 페이지 적용) ===")

    if not os.path.isfile(pdf_path):
        print(f"[오류] PDF 없음: {pdf_path}")
        sys.exit(1)

    doc = open_pdf(pdf_path)
    total_pages = doc.page_count
    print(f"PDF 총 페이지: {total_pages}")

    if not (1 <= ref_page <= total_pages):
        print(f"[오류] reference_page({ref_page})가 1~{total_pages} 범위 아님")
        doc.close()
        sys.exit(1)

    # 기준 좌표를 상대좌표로 얻기 (필요하면 nth, pad 조절)
    rel_clip = find_ref_clip(doc, ref_text, ref_page, nth=1, pad=0)
    if rel_clip is None:
        print(f"[오류] p{ref_page}에서 '{ref_text}'을(를) 찾을 수 없음")
        doc.close()
        sys.exit(1)
    print(f"기준 좌표(상대): {tuple(round(v, 4) for v in rel_clip)}")

    # 대상 시트 결합 + EQT/TEXT 패스스루
    dfs = []
    passthrough = {}
    for sheet in ["LINE", "PID_NO", "EQT", "TEXT"]:
        try:
            df = pd.read_excel(input_excel, sheet_name=sheet)
            if sheet in ("LINE", "PID_NO"):
                df["Sheet"] = sheet
                dfs.append(df)
                print(f"  {sheet}: {len(df)}건")
            else:
                passthrough[sheet] = df
                print(f"  {sheet}: {len(df)}건 (패스스루)")
        except Exception as e:
            print(f"  [경고] {sheet} 시트 로드 실패: {e}")

    if not dfs:
        print("[오류] 처리할 데이터 없음")
        doc.close()
        return cfg.STEP2_EXCEL

    df_all = pd.concat(dfs, ignore_index=True)

    # 행별 페이지 인덱스 결정
    def _resolve_page_idx(row) -> int:
        # A: 명시적 Page 열 (1-based)
        if "Page" in row and pd.notna(row["Page"]):
            try:
                return int(row["Page"]) - 1
            except Exception:
                pass
        # B: Source 파일명 숫자
        if "Source" in row and isinstance(row["Source"], str):
            stem = Path(row["Source"]).stem
            if stem.isdigit():
                return int(stem) - 1
        # C: 기본 ref_page
        return ref_page - 1

    df_all["pg_idx"] = df_all.apply(_resolve_page_idx, axis=1)

    # 페이지별 1회 추출 후 캐시
    page_text_cache: Dict[int, str] = {}
    extracted = [""] * len(df_all)

    for pg in sorted(set(df_all["pg_idx"])):
        if not (0 <= pg < total_pages):
            continue

        rows = df_all.index[df_all["pg_idx"] == pg]
        if len(rows) == 0:
            continue

        page = doc.load_page(pg)
        abs_clip = rect_from_relative(rel_clip, page)
        # abs_clip = pad_rect(abs_clip, pad=0)  # 필요시 여유 마진

        try:
            text = extract_text_in_rect(page, abs_clip)
        except Exception as e:
            print(f"  [오류] p{pg+1} 추출 실패: {e}")
            text = ""

        page_text_cache[pg] = text
        preview = text[:40] + ("..." if len(text) > 40 else "")
        print(f"  ▶ p{pg+1}: {len(rows)}행 채움 -> '{preview}'")

        for i in rows:
            extracted[i] = text

    df_all["ExtractedText"] = extracted
    df_all.drop(columns=["pg_idx"], inplace=True)

    # 저장: LINE/PID_NO + EQT/TEXT 패스스루
    with pd.ExcelWriter(cfg.STEP2_EXCEL, engine="xlsxwriter") as w:
        for s in df_all["Sheet"].unique():
            df_s = df_all[df_all["Sheet"] == s].drop(columns=["Sheet"])
            df_s.to_excel(w, sheet_name=s, index=False)
        for s, df_pas in passthrough.items():
            df_pas.to_excel(w, sheet_name=s, index=False)

    doc.close()
    print(f"STEP2 완료: '{cfg.STEP2_EXCEL}'")
    return cfg.STEP2_EXCEL


# ---------- STEP3: 최종 출력(정제 없이) ----------
def step3_final_output(input_excel: str) -> str:
    print("\n=== STEP3: 최종 결과 생성 ===")
    sheets = ["LINE", "PID_NO", "EQT", "TEXT"]
    all_ = []
    for s in sheets:
        try:
            df = pd.read_excel(input_excel, sheet_name=s)
            df["Classification"] = s
            all_.append(df)
            print(f"  {s}: {len(df)}건")
        except Exception as e:
            print(f"  [경고] {s} 시트 로드 실패: {e}")

    if not all_:
        print("[오류] 처리할 데이터 없음")
        return cfg.STEP3_EXCEL

    dfc = pd.concat(all_, ignore_index=True).sort_values(["Source", "Classification"])
    priority = ["Text", "Source", "Classification", "Label", "Confidence", "ExtractedText"]
    cols = [c for c in priority if c in dfc.columns] + [c for c in dfc.columns if c not in priority]
    dfc = dfc[cols]

    with pd.ExcelWriter(cfg.STEP3_EXCEL, engine="xlsxwriter") as w:
        dfc.to_excel(w, sheet_name="ALL", index=False)
        for s in sheets:
            sub = dfc[dfc["Classification"] == s]
            if not sub.empty:
                sub.to_excel(w, sheet_name=s, index=False)

        vc = dfc["Classification"].value_counts()
        pd.DataFrame({
            "Classification": vc.index,
            "Count": vc.values,
            "Percentage": (vc.values / len(dfc) * 100).round(2)
        }).to_excel(w, sheet_name="Statistics", index=False)

    # 샘플 로그
    print("=== 분류 결과 샘플 ===")
    for cls in dfc["Classification"].unique():
        samples = dfc[dfc["Classification"] == cls].head(3)
        for _, row in samples.iterrows():
            t = row.get("Text", "")
            t = t[:50] + ("..." if isinstance(t, str) and len(t) > 50 else "")
            conf = float(row.get("Confidence", 0)) * 100
            print(f"[{cls}] {t} (신뢰도: {conf:.1f}%)")

    print(f"✅ STEP3 완료: '{cfg.STEP3_EXCEL}'")
    return cfg.STEP3_EXCEL


# ---------- STEP4: 패턴 학습 기반 후처리 ----------
def step4_post_processing(input_excel: str) -> str:
    """
    패턴 학습 기반 후처리:
    1) LINE, EQT 카테고리의 상위 N개 데이터에서 패턴 학습
    2) 학습된 패턴으로 전체 데이터 재검증
    3) 패턴에 매칭되지 않는 데이터는 TEXT로 재분류
    4) 재분류된 데이터와 통계를 포함한 최종 엑셀 생성
    """
    print("\n=== STEP4: 패턴 학습 기반 후처리 ===")

    # 전체 데이터 로드
    try:
        df_all = pd.read_excel(input_excel, sheet_name="ALL")
        print(f"입력 파일: {input_excel}")
        print(f"총 데이터 수: {len(df_all)}")
    except Exception as e:
        print(f"[오류] 데이터 로드 실패: {e}")
        return cfg.STEP4_EXCEL

    # 원본 분류 통계
    print("\n📊 원본 분류 통계:")
    original_stats = df_all['Classification'].value_counts()
    for cls, count in original_stats.items():
        print(f"  {cls}: {count}")

    # 패턴 학습 및 재검증 대상 카테고리
    target_categories = ['LINE', 'EQT']
    all_stats = {}

    refined_dfs = []

    for category in target_categories:
        df_cat = df_all[df_all['Classification'] == category].copy()

        if len(df_cat) == 0:
            print(f"\n[{category}] 데이터가 없어 스킵합니다.")
            continue

        # 패턴 학습 및 재검증
        df_refined, stats = post_process_with_patterns(
            df_cat,
            category=category,
            text_column='Text',
            top_n=cfg.PATTERN_TOP_N,
            min_frequency=cfg.PATTERN_MIN_FREQUENCY,
            min_pattern_coverage=cfg.PATTERN_MIN_COVERAGE
        )

        refined_dfs.append(df_refined)
        all_stats[category] = stats

    # 재검증하지 않은 카테고리 (PID_NO, TEXT) 추가
    for category in ['PID_NO', 'TEXT']:
        df_cat = df_all[df_all['Classification'] == category].copy()
        if len(df_cat) > 0:
            df_cat['PatternMatched'] = True  # 기본적으로 True
            df_cat['OriginalClassification'] = category
            refined_dfs.append(df_cat)

    # 모든 데이터 통합
    if refined_dfs:
        df_final = pd.concat(refined_dfs, ignore_index=True)
    else:
        print("[경고] 처리된 데이터가 없습니다.")
        df_final = df_all.copy()
        df_final['PatternMatched'] = True
        df_final['OriginalClassification'] = df_final['Classification']

    # 정렬
    df_final = df_final.sort_values(['Source', 'Classification'])

    # 컬럼 순서 조정
    priority = [
        'Text', 'Source', 'Classification', 'OriginalClassification',
        'PatternMatched', 'Label', 'Confidence', 'ExtractedText', 'RejectionReason'
    ]
    cols = [c for c in priority if c in df_final.columns] + \
           [c for c in df_final.columns if c not in priority]
    df_final = df_final[cols]

    # 최종 분류 통계
    print("\n✅ 최종 분류 통계:")
    final_stats = df_final['Classification'].value_counts()
    for cls, count in final_stats.items():
        print(f"  {cls}: {count}")

    # 재분류 통계
    reclassified = df_final[df_final['Classification'] != df_final.get('OriginalClassification', df_final['Classification'])]
    if len(reclassified) > 0:
        print(f"\n🔄 재분류된 데이터: {len(reclassified)}건")
        reclass_stats = reclassified['OriginalClassification'].value_counts()
        for orig_cls, count in reclass_stats.items():
            print(f"  {orig_cls} → TEXT: {count}건")

    # 엑셀 저장
    os.makedirs(os.path.dirname(cfg.STEP4_EXCEL), exist_ok=True)

    with pd.ExcelWriter(cfg.STEP4_EXCEL, engine="xlsxwriter") as w:
        # ALL 시트
        df_final.to_excel(w, sheet_name="ALL", index=False)

        # 카테고리별 시트
        for category in ['LINE', 'PID_NO', 'EQT', 'TEXT']:
            df_cat = df_final[df_final['Classification'] == category]
            if not df_cat.empty:
                df_cat.to_excel(w, sheet_name=category, index=False)

        # 통계 시트
        stats_data = []
        for cls, count in final_stats.items():
            original_count = original_stats.get(cls, 0)
            stats_data.append({
                'Classification': cls,
                'Original_Count': original_count,
                'Final_Count': count,
                'Change': count - original_count,
                'Percentage': round(count / len(df_final) * 100, 2)
            })

        pd.DataFrame(stats_data).to_excel(w, sheet_name="Statistics", index=False)

        # 패턴 학습 통계 시트
        pattern_stats_data = []
        for category, stats in all_stats.items():
            pattern_stats_data.append({
                'Category': category,
                'Total_Texts': stats.get('total_texts', 0),
                'Unique_Patterns': stats.get('total_unique_patterns', 0),
                'Coverage_Count': stats.get('coverage_count', 0),
                'Coverage_Ratio': round(stats.get('coverage_ratio', 0) * 100, 2),
                'Accepted': stats.get('accepted_count', 0),
                'Rejected': stats.get('rejected_count', 0),
                'Acceptance_Rate': round(stats.get('acceptance_rate', 0) * 100, 2)
            })

            # 상위 패턴 추가
            if 'top_patterns' in stats:
                for i, (pattern, freq) in enumerate(stats['top_patterns'][:10], 1):
                    pattern_stats_data.append({
                        'Category': f"{category}_Pattern_{i}",
                        'Pattern': pattern,
                        'Frequency': freq
                    })

        if pattern_stats_data:
            pd.DataFrame(pattern_stats_data).to_excel(w, sheet_name="Pattern_Stats", index=False)

        # 거부된 데이터 시트 (재분류된 데이터)
        if len(reclassified) > 0:
            reclassified.to_excel(w, sheet_name="Reclassified", index=False)

    print(f"\n✅ STEP4 완료: '{cfg.STEP4_EXCEL}'")
    print(f"   - 총 데이터: {len(df_final)}건")
    print(f"   - 재분류: {len(reclassified)}건")

    return cfg.STEP4_EXCEL
