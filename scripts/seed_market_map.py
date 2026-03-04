
from __future__ import annotations

CATEGORY_MAP = {
    "US-current-affairs": "Politics",
    "Crypto": "Crypto",
    "Tech": "Technology",
    "Pop-Culture": "Culture",
    "Sports": "Sports",
    "Economics": "Economics",
    "Weather": "Weather",
    "Science": "Science",
}


def normalize_category(raw: str) -> str:
    return CATEGORY_MAP.get(raw.strip(), raw.strip() or "Other")


if __name__ == "__main__":
    print("Category mappings:")
    for k, v in CATEGORY_MAP.items():
        print(f"  {k:25s} → {v}")
