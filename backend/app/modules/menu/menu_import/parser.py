"""
Role: Data Parsing Layer

This module contains logic to parse raw text extracted from menus, 
identifying prices, names, and menu categories using heuristics and regex.
"""

import re
from typing import List, Dict, Optional

PRICE_PATTERN = re.compile(r'(?:Rs\.?\s*)?(\d{2,4})(?:\.\d{1,2})?$')

def clean_line(line: str) -> str:
    return re.sub(r'\s+', ' ', line).strip()


def extract_price(line: str) -> Optional[int]:
    match = PRICE_PATTERN.search(line)
    if match:
        return int(match.group(1))
    return None


def extract_name(line: str, price: int) -> str:
    name = line.replace(str(price), "")
    name = re.sub(r'Rs\.?', '', name, flags=re.IGNORECASE)
    name = re.sub(r'[\-\.]+$', '', name)
    return name.strip()


def is_probable_category(line: str) -> bool:
    # Heuristic: uppercase or no price
    if extract_price(line):
        return False
    return line.isupper() or len(line.split()) <= 3


def parse_lines(lines: List[str]) -> Dict:
    categories = []
    items = []
    current_category = None

    for raw in lines:
        line = clean_line(raw)
        if not line:
            continue

        price = extract_price(line)

        if price is None:
            if is_probable_category(line):
                current_category = line.title()
                categories.append({
                    "name": current_category,
                    "confidence_score": 0.7
                })
            continue

        name = extract_name(line, price)

        items.append({
            "name": name,
            "price": price,
            "description": None,
            "category": current_category,
            "raw_text": raw,
            "confidence_score": 0.8
        })

    return {
        "categories": categories,
        "items": items
    }