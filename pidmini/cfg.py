import os

# ===== 경로/파일 =====
# INPUT_FOLDER: 기본 경로 (런타임에 PDF 추출 시 동적 변경됨)
INPUT_FOLDER = r"C:\temp_ai\txt"
OUTPUT_DIR   = r"C:\temp_ai"

STEP1_EXCEL = os.path.join(OUTPUT_DIR, "pid_text_output.xlsx")
STEP2_EXCEL = os.path.join(OUTPUT_DIR, "result_pid_no.xlsx")
STEP3_EXCEL = os.path.join(OUTPUT_DIR, "result_final.xlsx")
STEP4_EXCEL = os.path.join(OUTPUT_DIR, "result_final_refined.xlsx")

# 모델 폴더(로컬에 토크나이저/가중치 존재해야 함)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "best_deberta_pid_model")

# ===== 추론 옵션 =====
BATCH_SIZE = 32
MAX_LEN    = 512
LABEL_MAP  = {0: "EQT", 1: "LINE", 2: "PID_NO", 3: "TEXT"}
USE_FAST_TOKENIZER = False          # DeBERTa 변환 이슈 회피
TOKENIZERS_PARALLELISM = "false"    # 경고 억제

# ===== 패턴 학습 및 후처리 옵션 =====
PATTERN_TOP_N = 100                 # 패턴 학습에 사용할 상위 N개 데이터
PATTERN_MIN_FREQUENCY = 2           # 최소 패턴 빈도
PATTERN_MIN_COVERAGE = 0.1          # 최소 패턴 커버리지 (10%)
