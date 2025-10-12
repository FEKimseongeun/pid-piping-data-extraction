# pip install pymupdf openpyxl
import re, json, fitz
import pandas as pd
from pathlib import Path

PDF = r"./test_file/01.HE_1_31.pdf"  # 또는 로컬 경로

# 1) 라인넘버 정규식 (너가 쓰는 형식 기준: ####-XXXX-####-##-XXXXXXXXXXXX-XX)
# - 앞 세그먼트(Area 또는 Unit): 숫자 3~5
# - 서비스코드/미디어: 대문자+숫자(2~6) 예: P97, CWR, CWS, HC, HS, MSS 등
# - 시퀀스: 3~4자리
# - 사이즈: 2~3자리
# - 스펙/라인스펙: 대문자/숫자 8~14 (예: ACB3B02SW51)
# - Tail: -HE/-HN/-NN 등 2~3자
LINE_RE = re.compile(
    r"\b\d{3,5}-[A-Z0-9]{2,6}-\d{3,4}-\d{2,3}-[A-Z0-9]{8,14}-[A-Z0-9]{2,3}\b"
)

# 2) 줄바꿈으로 끊긴 라인넘버 병합용: 끝이 하이픈으로 끝나고 다음 줄이 영숫자로 시작하면 붙이기
def merge_broken_lines(text: str) -> str:
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        cur = lines[i].strip()
        while i + 1 < len(lines) and cur.endswith("-") and lines[i+1].strip()[:1].isalnum():
            cur = (cur + lines[i+1].strip())
            i += 1
        out.append(cur)
        i += 1
    return "\n".join(out)

doc = fitz.open(PDF)
page_map = {}

for pi in range(len(doc)):
    raw = doc[pi].get_text("text")
    merged = merge_broken_lines(raw)
    # 3) 페이지에서 라인넘버 찾기
    found = set(re.findall(LINE_RE, merged))
    page_map[pi+1] = sorted(found)

# 4) 저장
Path("test_file/page_line_numbers.json").write_text(json.dumps(page_map, indent=2), encoding="utf-8")

rows = []
for p, arr in page_map.items():
    for ln in arr:
        rows.append({"page": p, "line_no": ln})
pd.DataFrame(rows).to_excel("test_file/page_line_numbers.xlsx", index=False)

print(f"Pages: {len(doc)} | Extracted LINE NO count: {sum(len(v) for v in page_map.values())}")
