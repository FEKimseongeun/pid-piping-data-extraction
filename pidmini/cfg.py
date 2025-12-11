import os

# ===== 경로/파일 =====
# INPUT_FOLDER: 기본 경로 (런타임에 PDF 추출 시 동적 변경됨)
INPUT_FOLDER = r"C:\temp_ai\txt"
OUTPUT_DIR   = r"C:\temp_ai"

STEP1_EXCEL = os.path.join(OUTPUT_DIR, "pid_text_output.xlsx")
STEP2_EXCEL = os.path.join(OUTPUT_DIR, "result_pid_no.xlsx")
STEP3_EXCEL = os.path.join(OUTPUT_DIR, "result_final.xlsx")

# 모델 폴더(로컬에 토크나이저/가중치 존재해야 함)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_DIR = os.path.join(PROJECT_ROOT, "models", "best_deberta_pid_model")

# ===== 추론 옵션 =====
BATCH_SIZE = 32
MAX_LEN    = 512
LABEL_MAP  = {0: "EQT", 1: "LINE", 2: "PID_NO", 3: "TEXT"}
USE_FAST_TOKENIZER = False          # DeBERTa 변환 이슈 회피
TOKENIZERS_PARALLELISM = "false"    # 경고 억제
