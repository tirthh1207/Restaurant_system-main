from .extractor import extract
from .parser import parse_lines
from .validator import validate


def process_menu(file_path: str):
    raw_text = extract(file_path)

    lines = raw_text.split("\n")

    parsed = parse_lines(lines)

    issues = validate(parsed["items"])

    return {
        "categories": parsed["categories"],
        "items": parsed["items"],
        "issues": issues
    }