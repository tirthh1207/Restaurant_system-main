import fitz  # PyMuPDF
from .ocr import run_ocr


def is_text_pdf(file_path: str) -> bool:
    doc = fitz.open(file_path)
    for page in doc:
        if page.get_text().strip():
            return True
    return False


def extract_pdf_text(file_path: str) -> str:
    doc = fitz.open(file_path)
    text = ""
    for page in doc:
        text += page.get_text()
    return text


def extract(file_path: str) -> str:
    if file_path.endswith(".pdf") and is_text_pdf(file_path):
        return extract_pdf_text(file_path)
    else:
        return run_ocr(file_path)