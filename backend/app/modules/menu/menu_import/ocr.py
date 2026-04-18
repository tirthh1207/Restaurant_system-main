"""
Role: OCR Utility

This module provides Optical Character Recognition (OCR) functionality
to extract text from images.
"""

import pytesseract
from PIL import Image

def run_ocr(image_path: str) -> str:
    image = Image.open(image_path)
    text = pytesseract.image_to_string(image)
    return text