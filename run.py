import sys
from pidmini.steps import step1_text_classifier, step2_add_extracted, step3_final_output, step4_post_processing

def main():
    if len(sys.argv) != 4:
        print("Usage: python run.py <PDF_PATH> <REFERENCE_TEXT> <REFERENCE_PAGE>")
        sys.exit(1)

    pdf_path, ref_text, ref_page_str = sys.argv[1], sys.argv[2], sys.argv[3]
    try:
        ref_page = int(ref_page_str)
    except ValueError:
        print("[오류] REFERENCE_PAGE는 숫자여야 합니다."); sys.exit(1)

    out1 = step1_text_classifier()
    out2 = step2_add_extracted(pdf_path, ref_text, ref_page, out1)
    out3 = step3_final_output(out2)
    out4 = step4_post_processing(out3)
    print("\n=== 파이프라인 완료 ===")
    print("최종 파일:", out4)

if __name__ == "__main__":
    main()
