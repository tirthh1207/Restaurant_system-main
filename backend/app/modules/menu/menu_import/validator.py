"""
Role: Import Validation Layer

This module checks the parsed draft items for potential issues like
missing prices or malformed names before they are published.
"""

from typing import List, Dict


def validate(items: List[Dict]) -> List[Dict]:
    """
    Validates a list of parsed menu items to flag potential data issues.
    
    Args:
        items: List of dictionaries representing drafted menu items.
        
    Returns:
        A list of dictionaries characterizing any issues found.
    """
    issues = []

    for item in items:
        if not item.get("price"):
            issues.append({
                "type": "missing_price",
                "message": f"Missing price for item name: '{item.get('name', 'Unknown')}'",
                "severity": "high"
            })

        if len(item.get("name", "")) < 2:
            issues.append({
                "type": "invalid_name",
                "message": f"Invalid name: '{item.get('name', '')}'",
                "severity": "medium"
            })

        if "+" in item.get("raw_text", "").lower():
            issues.append({
                "type": "possible_modifier",
                "message": item.get("raw_text", ""),
                "severity": "low"
            })

    return issues