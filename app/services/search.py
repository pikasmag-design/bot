from typing import Dict, List


def parse_query(text: str) -> List[Dict[str, str]]:
    return [{"raw": text, "qty": "1"}]


def match_products(items: List[Dict[str, str]]) -> List[Dict[str, str]]:
    return [{"raw": item["raw"], "candidates": []} for item in items]
