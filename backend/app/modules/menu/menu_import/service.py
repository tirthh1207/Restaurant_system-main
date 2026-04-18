"""
Role: Import Business Logic Layer

This module orchestrates the extraction, parsing, validation, and publishing 
of the imported menu data.
"""

from .extractor import extract
from .parser import parse_lines
from .validator import validate

from .publisher import publish

def process_menu(file_path: str):
    """
    Coordinates the menu processing pipeline: extraction -> parsing -> validation -> publishing.
    
    Args:
        file_path: The path to the uploaded file.
        
    Returns:
        A dictionary containing the published categories, items, and any issues found.
    """
    raw_text = extract(file_path)
    lines = raw_text.split("\n")
    parsed = parse_lines(lines)
    issues = validate(parsed["items"])
    
    # Send parsed draft to the publisher to save to DB
    published_data = publish(parsed)

    return {
        "published_menu": published_data,
        "raw_categories": parsed["categories"],
        "issues": issues
    }