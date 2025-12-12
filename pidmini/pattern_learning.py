# pidmini/pattern_learning.py
import re
from collections import Counter
from typing import List, Dict, Tuple, Set
import pandas as pd


def text_to_pattern(text: str) -> str:
    """
    텍스트를 정규식 패턴으로 변환
    예: "123-ABC-456" -> r"\d+-[A-Z]+-\d+"

    Args:
        text: 원본 텍스트

    Returns:
        정규식 패턴 문자열
    """
    if not isinstance(text, str) or not text.strip():
        return ""

    pattern = []
    i = 0
    text = text.strip()

    while i < len(text):
        char = text[i]

        # 연속된 숫자
        if char.isdigit():
            j = i
            while j < len(text) and text[j].isdigit():
                j += 1
            pattern.append(r'\d+')
            i = j

        # 연속된 대문자
        elif char.isupper() and char.isalpha():
            j = i
            while j < len(text) and text[j].isupper() and text[j].isalpha():
                j += 1
            pattern.append(r'[A-Z]+')
            i = j

        # 연속된 소문자
        elif char.islower() and char.isalpha():
            j = i
            while j < len(text) and text[j].islower() and text[j].isalpha():
                j += 1
            pattern.append(r'[a-z]+')
            i = j

        # 공백
        elif char.isspace():
            j = i
            while j < len(text) and text[j].isspace():
                j += 1
            pattern.append(r'\s+')
            i = j

        # 특수문자 (이스케이프 필요)
        else:
            escaped = re.escape(char)
            pattern.append(escaped)
            i += 1

    return ''.join(pattern)


def learn_patterns(
    texts: List[str],
    top_n: int = 100,
    min_frequency: int = 2
) -> List[Tuple[str, int]]:
    """
    텍스트 리스트에서 가장 빈번한 패턴을 학습

    Args:
        texts: 텍스트 리스트
        top_n: 분석할 최대 텍스트 수 (상위 N개)
        min_frequency: 최소 빈도수

    Returns:
        (패턴, 빈도수) 튜플 리스트, 빈도수 내림차순 정렬
    """
    # 상위 N개만 분석
    sample_texts = texts[:top_n]

    # 각 텍스트를 패턴으로 변환
    patterns = []
    for text in sample_texts:
        if isinstance(text, str) and text.strip():
            pattern = text_to_pattern(text)
            if pattern:
                patterns.append(pattern)

    # 패턴 빈도 계산
    pattern_counter = Counter(patterns)

    # 최소 빈도 이상인 패턴만 필터링, 빈도순 정렬
    frequent_patterns = [
        (pattern, count)
        for pattern, count in pattern_counter.most_common()
        if count >= min_frequency
    ]

    return frequent_patterns


def compile_patterns(pattern_list: List[Tuple[str, int]]) -> List[re.Pattern]:
    """
    패턴 문자열 리스트를 컴파일된 정규식 객체로 변환

    Args:
        pattern_list: (패턴 문자열, 빈도수) 튜플 리스트

    Returns:
        컴파일된 정규식 객체 리스트
    """
    compiled = []
    for pattern_str, _ in pattern_list:
        try:
            # 전체 문자열 매칭 (^...$)
            compiled_pattern = re.compile(f'^{pattern_str}$')
            compiled.append(compiled_pattern)
        except re.error as e:
            print(f"[경고] 패턴 컴파일 실패: {pattern_str} - {e}")

    return compiled


def validate_with_patterns(
    text: str,
    compiled_patterns: List[re.Pattern]
) -> bool:
    """
    텍스트가 학습된 패턴 중 하나라도 매칭되는지 검증

    Args:
        text: 검증할 텍스트
        compiled_patterns: 컴파일된 정규식 패턴 리스트

    Returns:
        하나라도 매칭되면 True, 아니면 False
    """
    if not isinstance(text, str) or not text.strip():
        return False

    text = text.strip()

    for pattern in compiled_patterns:
        if pattern.match(text):
            return True

    return False


def get_pattern_stats(
    texts: List[str],
    patterns: List[Tuple[str, int]],
    top_display: int = 10
) -> Dict:
    """
    패턴 학습 통계 정보 생성

    Args:
        texts: 원본 텍스트 리스트
        patterns: 학습된 (패턴, 빈도수) 리스트
        top_display: 출력할 상위 패턴 수

    Returns:
        통계 정보 딕셔너리
    """
    total_texts = len(texts)
    total_patterns = len(patterns)

    # 상위 패턴의 커버리지 계산
    if patterns:
        top_patterns = patterns[:top_display]
        coverage = sum(count for _, count in top_patterns)
    else:
        top_patterns = []
        coverage = 0

    stats = {
        "total_texts": total_texts,
        "total_unique_patterns": total_patterns,
        "top_patterns": top_patterns,
        "coverage_count": coverage,
        "coverage_ratio": coverage / total_texts if total_texts > 0 else 0
    }

    return stats


def post_process_with_patterns(
    df: pd.DataFrame,
    category: str,
    text_column: str = "Text",
    top_n: int = 100,
    min_frequency: int = 2,
    min_pattern_coverage: float = 0.1
) -> Tuple[pd.DataFrame, Dict]:
    """
    데이터프레임의 특정 카테고리에 대해 패턴 학습 후 재검증

    Args:
        df: 원본 데이터프레임
        category: 대상 카테고리 (예: "LINE", "EQT")
        text_column: 텍스트가 있는 컬럼명
        top_n: 패턴 학습에 사용할 상위 N개 데이터
        min_frequency: 최소 패턴 빈도
        min_pattern_coverage: 최소 패턴 커버리지 (학습된 패턴이 이 비율 이상 커버해야 유효)

    Returns:
        (검증된 데이터프레임, 통계 정보)
    """
    if text_column not in df.columns:
        print(f"[경고] '{text_column}' 컬럼이 없습니다.")
        return df, {}

    # 텍스트 추출
    texts = df[text_column].tolist()

    # 패턴 학습
    patterns = learn_patterns(texts, top_n=top_n, min_frequency=min_frequency)

    # 통계 정보
    stats = get_pattern_stats(texts, patterns)

    print(f"\n[{category}] 패턴 학습 결과:")
    print(f"  총 데이터 수: {stats['total_texts']}")
    print(f"  고유 패턴 수: {stats['total_unique_patterns']}")
    print(f"  상위 {len(stats['top_patterns'])}개 패턴 커버리지: {stats['coverage_count']}/{stats['total_texts']} ({stats['coverage_ratio']*100:.1f}%)")

    # 패턴이 충분하지 않으면 재검증 스킵
    if not patterns or stats['coverage_ratio'] < min_pattern_coverage:
        print(f"  ⚠️  패턴 커버리지가 {min_pattern_coverage*100}% 미만이므로 재검증을 스킵합니다.")
        return df, stats

    # 상위 패턴 출력
    print(f"\n  📊 상위 {min(10, len(patterns))}개 패턴:")
    for i, (pattern, count) in enumerate(patterns[:10], 1):
        print(f"    {i}. {pattern} (빈도: {count})")

    # 패턴 컴파일
    compiled_patterns = compile_patterns(patterns)

    if not compiled_patterns:
        print(f"  ⚠️  컴파일된 패턴이 없어 재검증을 스킵합니다.")
        return df, stats

    # 재검증: 패턴에 매칭되지 않는 데이터는 TEXT로 재분류
    df_copy = df.copy()
    original_count = len(df_copy)

    df_copy['PatternMatched'] = df_copy[text_column].apply(
        lambda x: validate_with_patterns(x, compiled_patterns)
    )

    rejected_count = (~df_copy['PatternMatched']).sum()
    accepted_count = df_copy['PatternMatched'].sum()

    # 재분류 정보 추가
    df_copy['OriginalClassification'] = category
    df_copy.loc[~df_copy['PatternMatched'], 'Classification'] = 'TEXT'
    df_copy.loc[~df_copy['PatternMatched'], 'RejectionReason'] = 'Pattern mismatch'

    print(f"\n  ✅ 재검증 완료:")
    print(f"    승인: {accepted_count}/{original_count} ({accepted_count/original_count*100:.1f}%)")
    print(f"    거부(TEXT로 재분류): {rejected_count}/{original_count} ({rejected_count/original_count*100:.1f}%)")

    # 거부된 샘플 예시
    if rejected_count > 0:
        rejected_samples = df_copy[~df_copy['PatternMatched']][text_column].head(5).tolist()
        print(f"\n  🚫 거부된 샘플 (상위 5개):")
        for i, sample in enumerate(rejected_samples, 1):
            preview = str(sample)[:60] + ("..." if len(str(sample)) > 60 else "")
            print(f"    {i}. {preview}")

    stats['accepted_count'] = accepted_count
    stats['rejected_count'] = rejected_count
    stats['acceptance_rate'] = accepted_count / original_count if original_count > 0 else 0

    return df_copy, stats
