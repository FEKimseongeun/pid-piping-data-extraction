# P&ID 텍스트 추출 및 분류 시스템

P&ID (Piping & Instrumentation Diagram) 도면에서 Line Number, Equipment Number, P&ID Number 등을 AI 기반으로 자동 추출하고 분류하는 프로그램입니다.

## 🎯 주요 기능

- **AI 기반 텍스트 분류**: 파인튜닝된 DeBERTa 모델로 P&ID 텍스트를 4가지 카테고리로 자동 분류
  - `LINE`: Line Number (배관 번호)
  - `EQT`: Equipment Number (장비 번호)
  - `PID_NO`: P&ID Drawing Number (도면 번호)
  - `TEXT`: 기타 텍스트

- **패턴 학습 기반 후처리 ⭐ NEW**: 프로젝트별로 다른 LINE NO/EQT NO 규칙을 자동으로 학습하여 데이터 품질 향상
  - 상위 100개 데이터에서 정규식 패턴 자동 추출
  - 빈도 기반 패턴 검증으로 오분류 필터링
  - TEXT로 재분류된 데이터 추적 가능

- **배치 처리 & 엑셀 출력**: 여러 페이지 자동 처리 후 시트별 분류된 엑셀 파일 생성

- **CLI & GUI 지원**: 명령줄과 Tkinter GUI 모두 지원

## 🏗️ 시스템 아키텍처

```
P&ID PDF
    ↓
Power Automate (전처리)
├─ PDF → 페이지별 텍스트 추출 (C:/temp_ai경로에 추출)
└─ 각 페이지당 .txt 파일 생성
    ↓
STEP 1: AI 텍스트 분류
├─ Fine-tuned DeBERTa Model
│  (Base: microsoft/deberta-v3-base)
├─ txt 파일 배치 처리
└─ 4-Class Classification
    ↓
STEP 2: 좌표 기반 텍스트 추출
├─ 기준 페이지에서 좌표 탐색
├─ 상대 좌표 변환 (페이지 크기 호환)
└─ 모든 페이지에 적용하여 추출
    ↓
STEP 3: 최종 데이터 통합
├─ 분류별 시트 생성 (LINE, PID_NO, EQT, TEXT)
├─ 통합 시트 (ALL)
└─ 통계 시트 생성
    ↓
STEP 4: 패턴 학습 기반 후처리 ⭐ NEW
├─ LINE/EQT 상위 100개 데이터에서 패턴 자동 학습
├─ 정규식 패턴 추출 및 빈도 분석
├─ 학습된 패턴으로 전체 데이터 재검증
└─ 패턴 불일치 데이터는 TEXT로 재분류
    ↓
Excel 출력 (정제된 최종 결과)
```

## 🔧 설치 방법

### 1. 저장소 클론 및 가상환경 설정
```bash
git clone <repository-url>
cd <repository-name>
python -m venv .venv
.venv\Scripts\activate  # Windows
```

### 2. 패키지 설치
```bash
pip install torch transformers pandas openpyxl xlsxwriter PyMuPDF
```

### 3. 파인튜닝된 모델 배치
**⚠️ 필수**: 커스텀 파인튜닝된 DeBERTa 모델 필요

```
project_root/
├── models/
│   └── best_deberta_pid_model/
│       ├── config.json
│       ├── pytorch_model.bin
│       ├── tokenizer_config.json
│       └── vocab.txt
```

**모델 정보:**
- Base: `microsoft/deberta-v3-base`
- Task: 4-Class Sequence Classification
- Training: P&ID 텍스트 라벨링 데이터로 파인튜닝
- **참고**: 모델 파일은 저장소에 포함되지 않음 (개인 자산)

### 4. Power Automate 전처리 설정
- PDF를 페이지별 txt 파일로 변환
- 출력 위치: `C:\temp_ai\txt\`
- 파일명 형식: `1.txt`, `2.txt`, ...

## 💻 사용 방법

### GUI 실행 (권장)
```bash
python run_gui.py
```
1. PDF 파일 경로 선택
2. 기준 텍스트 입력 (예: "LINE NO")
3. 기준 페이지 번호 입력 (예: 1)
4. 실행

### CLI 실행
```bash
python run.py <PDF_PATH> <REFERENCE_TEXT> <REFERENCE_PAGE>
```

**예시:**
```bash
python run.py "C:\Documents\PID_Drawing.pdf" "LINE NO" 1
```

## 📁 프로젝트 구조

```
project_root/
├── pidmini/
│   ├── cfg.py         # 설정 (경로, 모델 옵션)
│   ├── model.py       # 모델 로딩
│   ├── pdf.py         # PDF 처리 (PyMuPDF)
│   └── steps.py       # 3단계 파이프라인
├── models/            # 파인튜닝 모델 (gitignore)
├── run.py             # CLI 실행
├── run_gui.py         # GUI 실행
└── README.md
```

## 📦 생성 파일

`C:\temp_ai\` 디렉토리에 4개의 엑셀 파일 생성:
- `pid_text_output.xlsx`: STEP1 분류 결과
- `result_pid_no.xlsx`: STEP2 좌표 추출 결과
- `result_final.xlsx`: STEP3 통합 결과 (ALL, LINE, PID_NO, EQT, TEXT, Statistics 시트)
- `result_final_refined.xlsx`: **✅ STEP4 최종 정제 결과** (패턴 검증 완료)
  - `ALL`: 전체 데이터 (PatternMatched, OriginalClassification 컬럼 포함)
  - `LINE`, `PID_NO`, `EQT`, `TEXT`: 카테고리별 시트
  - `Statistics`: 분류 통계 (원본 vs 최종 비교)
  - `Pattern_Stats`: 학습된 패턴 통계 및 상위 패턴 목록
  - `Reclassified`: TEXT로 재분류된 데이터 추적

## 🔍 처리 흐름

1. **STEP1**: txt 파일들을 읽어 DeBERTa 모델로 텍스트 분류
2. **STEP2**: PDF에서 기준 좌표를 찾아 모든 페이지에 적용하여 데이터 추출
3. **STEP3**: 분류 결과와 추출 데이터를 통합하여 최종 엑셀 생성
4. **STEP4**: 패턴 학습으로 LINE/EQT 데이터 품질 검증 및 재분류

## 🔬 STEP4 패턴 학습 상세

### 왜 필요한가?
프로젝트/업무별로 LINE NO와 EQT NO의 네이밍 규칙이 모두 다릅니다:
- 프로젝트 A: `12-AB-1234-C1` (숫자-대문자-숫자-영숫자)
- 프로젝트 B: `L-100-P-01` (영문-숫자-영문-숫자)
- 프로젝트 C: `ABC-123-XY` (대문자-숫자-대문자)

AI 분류 모델만으로는 프로젝트별 특수한 규칙을 완벽히 학습하기 어렵습니다.

### 동작 원리
1. **패턴 추출**: LINE/EQT 상위 100개 데이터를 분석하여 정규식 패턴 자동 생성
   - 예: `"12-AB-1234"` → 패턴 `r"\d+-[A-Z]+-\d+"`
   - 예: `"P-100-XY"` → 패턴 `r"[A-Z]-\d+-[A-Z]+"`

2. **빈도 분석**: 가장 많이 나타나는 패턴을 식별
   - 최소 빈도: 2회 이상 (설정 가능)
   - 커버리지: 상위 패턴이 전체 데이터의 10% 이상 커버

3. **재검증**: 학습된 패턴으로 전체 데이터 검증
   - 패턴 매칭 ✅ → 해당 카테고리 유지
   - 패턴 불일치 ❌ → TEXT로 재분류

4. **추적 가능**: 재분류된 데이터는 별도 시트에 저장되어 검토 가능

### 설정 커스터마이징
`pidmini/cfg.py`에서 파라미터 조정 가능:
```python
PATTERN_TOP_N = 100           # 분석할 상위 데이터 수
PATTERN_MIN_FREQUENCY = 2     # 최소 패턴 빈도
PATTERN_MIN_COVERAGE = 0.1    # 최소 커버리지 (10%)
```

### 출력 예시
```
=== STEP4: 패턴 학습 기반 후처리 ===
입력 파일: result_final.xlsx
총 데이터 수: 1500

[LINE] 패턴 학습 결과:
  총 데이터 수: 450
  고유 패턴 수: 23
  상위 10개 패턴 커버리지: 412/450 (91.6%)

  📊 상위 10개 패턴:
    1. \d+-[A-Z]+-\d+-[A-Z]\d+ (빈도: 245)
    2. \d+-[A-Z]+-\d+ (빈도: 87)
    3. [A-Z]-\d+-[A-Z]+-\d+ (빈도: 42)
    ...

  ✅ 재검증 완료:
    승인: 432/450 (96.0%)
    거부(TEXT로 재분류): 18/450 (4.0%)
```
