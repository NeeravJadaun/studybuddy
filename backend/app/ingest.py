import os
from typing import List, Dict, Tuple
from pypdf import PdfReader

from .utils import clean_text

def extract_pages_from_pdf(pdf_path: str) -> List[Tuple[int, str]]:
    reader = PdfReader(pdf_path)
    pages: List[Tuple[int, str]] = []
    for i, page in enumerate(reader.pages, start=1):
        txt = page.extract_text() or ""
        txt = clean_text(txt)
        if txt:
            pages.append((i, txt))
    return pages

def extract_pages_from_text_file(path: str) -> List[Tuple[int, str]]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        txt = clean_text(f.read())
    return [(1, txt)] if txt else []

def chunk_pages(pages: List[Tuple[int, str]], chunk_chars: int = 1400, overlap: int = 250) -> List[Dict]:
    """
    Returns list of chunks:
      {chunk_id, page, text}
    Keeps chunks within a single page so citations are clean.
    """
    chunks: List[Dict] = []
    for page_num, text in pages:
        if not text:
            continue
        start = 0
        idx = 0
        while start < len(text):
            end = min(len(text), start + chunk_chars)
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "chunk_id": f"p{page_num}_c{idx}",
                    "page": page_num,
                    "text": chunk_text,
                })
            idx += 1
            if end == len(text):
                break
            start = max(0, end - overlap)
    return chunks
