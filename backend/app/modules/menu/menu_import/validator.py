from typing import List, Dict


def validate(items: List[Dict]) -> List[Dict]:
    issues = []

    for item in items:
        if not item["price"]:
            issues.append({
                "type": "missing_price",
                "message": f"Missing price for {item['name']}",
                "severity": "high"
            })

        if len(item["name"]) < 2:
            issues.append({
                "type": "invalid_name",
                "message": f"Invalid name: {item['name']}",
                "severity": "medium"
            })

        if "+" in item["raw_text"].lower():
            issues.append({
                "type": "possible_modifier",
                "message": item["raw_text"],
                "severity": "low"
            })

    return issues