import fitz  # PyMuPDF
from typing import Optional, Tuple

def open_pdf(path: str):
    return fitz.open(path)

def find_first_rect(page, text: str):
    rects = page.search_for(text)
    return rects[0] if rects else None

def extract_text_in_rect(page, rect) -> str:
    return page.get_text("text", clip=rect).strip() if rect else ""

# ========= 추가: 좌표 보정/호환 유틸 =========

def pad_rect(rect: fitz.Rect, pad: float) -> fitz.Rect:
    """사방으로 pad 만큼 확장 (pt 단위)"""
    if pad <= 0:
        return rect
    r = fitz.Rect(rect)
    r.x0 -= pad; r.y0 -= pad; r.x1 += pad; r.y1 += pad
    return r

def rect_to_relative(rect: fitz.Rect, page) -> Tuple[float, float, float, float]:
    """페이지 크기 대비 상대좌표(0~1)로 변환"""
    w, h = page.rect.width, page.rect.height
    return (rect.x0 / w, rect.y0 / h, rect.x1 / w, rect.y1 / h)

def rect_from_relative(rel: Tuple[float, float, float, float], page) -> fitz.Rect:
    """상대좌표(0~1)를 해당 페이지의 절대좌표로 복원"""
    w, h = page.rect.width, page.rect.height
    x0 = rel[0] * w; y0 = rel[1] * h; x1 = rel[2] * w; y1 = rel[3] * h
    return fitz.Rect(x0, y0, x1, y1)

def find_ref_clip(doc, ref_text: str, ref_page: int, nth: int = 1, pad: float = 0) -> Optional[Tuple[float, float, float, float]]:
    """
    기준 페이지(ref_page)에서 ref_text를 검색해 n번째(nth) 매치를 선택하고,
    (선택적) pad 확장 후 상대좌표(0~1)로 반환.
    """
    page = doc.load_page(ref_page - 1)
    rects = page.search_for(ref_text)
    if not rects:
        return None
    idx = max(1, nth) - 1
    idx = min(idx, len(rects) - 1)
    clip = pad_rect(rects[idx], pad)
    return rect_to_relative(clip, page)

def extract_pdf_to_txt(pdf_path: str, output_folder: Optional[str] = None) -> str:
    """
    Extract text from each page of a PDF to separate TXT files.

    Args:
        pdf_path: Path to input PDF file
        output_folder: Optional output folder. If None, creates temp folder.

    Returns:
        str: Path to folder containing extracted TXT files (1.txt, 2.txt, ...)

    Raises:
        FileNotFoundError: If PDF doesn't exist
        ValueError: If PDF has no pages
    """
    import os
    import tempfile

    # Validate PDF exists
    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    # Create output folder if not provided
    if output_folder is None:
        temp_base = tempfile.gettempdir()
        output_folder = os.path.join(temp_base, f"pid_extract_{os.getpid()}")

    os.makedirs(output_folder, exist_ok=True)

    # Open PDF document
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        raise ValueError(f"Cannot open PDF file: {e}")

    try:
        # Validate PDF has pages
        if doc.page_count == 0:
            raise ValueError("PDF has 0 pages")

        # Extract text from each page
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)

            # Extract text from page
            try:
                text = page.get_text("text")
            except Exception as e:
                # If extraction fails, create empty file with error comment
                text = f"# Error extracting page {page_num + 1}: {e}\n"

            # Save to TXT file (1-indexed naming: 1.txt, 2.txt, ...)
            txt_filename = f"{page_num + 1}.txt"
            txt_path = os.path.join(output_folder, txt_filename)

            with open(txt_path, "w", encoding="utf-8", errors="ignore") as f:
                f.write(text)

        return output_folder

    finally:
        # Always close the document
        doc.close()
