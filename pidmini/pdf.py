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
