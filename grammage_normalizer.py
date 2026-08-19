import re
from typing import Dict, Any, Optional

# Standard Conversion Factors to Base Units:
# Liquid -> ml
# Solid  -> g

CONVERSION_FACTORS = {
    # Liquid units (Standard: ml)
    "ml": ("ml", 1.0),
    "mls": ("ml", 1.0),
    "millilitre": ("ml", 1.0),
    "millilitres": ("ml", 1.0),
    "milliliter": ("ml", 1.0),
    "milliliters": ("ml", 1.0),
    "l": ("ml", 1000.0),
    "ltr": ("ml", 1000.0),
    "ltrs": ("ml", 1000.0),
    "litre": ("ml", 1000.0),
    "litres": ("ml", 1000.0),
    "liter": ("ml", 1000.0),
    "liters": ("ml", 1000.0),
    "fl oz": ("ml", 29.5735),
    "floz": ("ml", 29.5735),
    "cl": ("ml", 10.0),

    # Weight/Solid units (Standard: g)
    "g": ("g", 1.0),
    "gm": ("g", 1.0),
    "gms": ("g", 1.0),
    "gram": ("g", 1.0),
    "grams": ("g", 1.0),
    "kg": ("g", 1000.0),
    "kgs": ("g", 1000.0),
    "kilo": ("g", 1000.0),
    "kilogram": ("g", 1000.0),
    "kilograms": ("g", 1000.0),
    "oz": ("g", 28.3495),
    "ounce": ("g", 28.3495),
    "ounces": ("g", 28.3495),
    "lb": ("g", 453.592),
    "lbs": ("g", 453.592),
    "pound": ("g", 453.592),
    "pounds": ("g", 453.592),
}

# Regex patterns for unit matching
UNITS_REGEX_STR = r"(?:fl\s*oz|floz|millilitres?|milliliters?|litres?|liters?|kilograms?|grams?|ounces?|pounds?|ltrs?|kilos?|gms?|mls?|kg|lb|lbs|oz|cl|g|l)\b"


def normalize_grammage(raw_value: Any = None, title: str = "") -> Dict[str, Any]:
    """
    Normalizes grammage and pack count from raw grammage inputs and/or product titles.

    Returns dict with keys:
    - total_grammage_standard_unit: float or None
    - standard_unit: "ml" | "g" | None
    - pack_count: int
    - per_unit_size: float or None
    - grammage_parse_status: "parsed" | "unparsed"
    """
    raw_str = str(raw_value or "").strip()
    title_str = str(title or "").strip()

    # Combine text for holistic matching if raw_str is short or present
    candidates = []
    if raw_str and raw_str.lower() not in ("n/a", "nan", "none", "0", "0.0", "-"):
        candidates.append(raw_str)
    if title_str:
        candidates.append(title_str)

    if not candidates:
        return {
            "total_grammage_standard_unit": None,
            "standard_unit": None,
            "pack_count": 1,
            "per_unit_size": None,
            "grammage_parse_status": "unparsed"
        }

    for text in candidates:
        parsed = _try_parse_text(text)
        if parsed:
            # Check if title has an explicit pack count pattern (e.g. "Pack of 3") when parsed came from raw_value
            if parsed["pack_count"] == 1 and text != title_str and title_str:
                title_pack = _extract_pack_count(title_str)
                if title_pack > 1:
                    parsed["pack_count"] = title_pack
                    parsed["total_grammage_standard_unit"] = round(parsed["per_unit_size"] * title_pack, 2)
            return parsed

    return {
        "total_grammage_standard_unit": None,
        "standard_unit": None,
        "pack_count": 1,
        "per_unit_size": None,
        "grammage_parse_status": "unparsed"
    }


def _extract_pack_count(text: str) -> int:
    """Extract pack count if multipack pattern is in title."""
    text_lower = text.lower()
    patterns = [
        r'\b(\d+)\s*(?:x|\*)\s*\d+',
        r'pack\s*of\s*(\d+)',
        r'set\s*of\s*(\d+)',
        r'(\d+)\s*-?\s*pack\b',
        r'twin\s*pack',
        r'dual\s*pack',
        r'triple\s*pack'
    ]
    if "twin pack" in text_lower or "dual pack" in text_lower:
        return 2
    if "triple pack" in text_lower:
        return 3

    for p in patterns:
        m = re.search(p, text_lower)
        if m and m.groups():
            try:
                cnt = int(m.group(1))
                if 1 <= cnt <= 100:
                    return cnt
            except ValueError:
                pass
    return 1


def _try_parse_text(text: str) -> Optional[Dict[str, Any]]:
    """Attempts to match multipack and single unit patterns in text."""
    text_clean = text.lower().replace(",", "")

    # Multipack Pattern 1: "3 x 250 ml", "3x250ml", "2 * 500 g"
    p1 = re.search(r'\b(\d+)\s*(?:x|\*)\s*(\d+(?:\.\d+)?)\s*(' + UNITS_REGEX_STR + r')', text_clean)
    if p1:
        pack_cnt = int(p1.group(1))
        size_val = float(p1.group(2))
        unit_str = p1.group(3).strip()
        return _build_result(pack_cnt, size_val, unit_str)

    # Multipack Pattern 2: "250 ml x 3", "500g * 2"
    p2 = re.search(r'\b(\d+(?:\.\d+)?)\s*(' + UNITS_REGEX_STR + r')\s*(?:x|\*)\s*(\d+)\b', text_clean)
    if p2:
        size_val = float(p2.group(1))
        unit_str = p2.group(2).strip()
        pack_cnt = int(p2.group(3))
        return _build_result(pack_cnt, size_val, unit_str)

    # Multipack Pattern 3: "pack of 3, 250 ml", "pack of 2 500g"
    p3 = re.search(r'pack\s*of\s*(\d+)\s*(?:[,\-\s]+)\s*(\d+(?:\.\d+)?)\s*(' + UNITS_REGEX_STR + r')', text_clean)
    if p3:
        pack_cnt = int(p3.group(1))
        size_val = float(p3.group(2))
        unit_str = p3.group(3).strip()
        return _build_result(pack_cnt, size_val, unit_str)

    # Multipack Pattern 4: "250 ml pack of 3"
    p4 = re.search(r'(\d+(?:\.\d+)?)\s*(' + UNITS_REGEX_STR + r')\s*(?:[,\-\s]+)\s*pack\s*of\s*(\d+)', text_clean)
    if p4:
        size_val = float(p4.group(1))
        unit_str = p4.group(2).strip()
        pack_cnt = int(p4.group(3))
        return _build_result(pack_cnt, size_val, unit_str)

    # Single Pack Pattern: "236 ml", "1 ltr", "500g", "1.5 kg"
    p_single = re.search(r'\b(\d+(?:\.\d+)?)\s*(' + UNITS_REGEX_STR + r')', text_clean)
    if p_single:
        size_val = float(p_single.group(1))
        unit_str = p_single.group(2).strip()
        pack_cnt = _extract_pack_count(text_clean)
        return _build_result(pack_cnt, size_val, unit_str)

    return None


def _build_result(pack_count: int, size_val: float, unit_str: str) -> Optional[Dict[str, Any]]:
    """Applies conversion factors to build standardized output dict."""
    unit_clean = unit_str.lower().strip()
    if unit_clean not in CONVERSION_FACTORS:
        return None

    std_unit, factor = CONVERSION_FACTORS[unit_clean]
    per_unit_std = round(size_val * factor, 2)
    total_std = round(per_unit_std * pack_count, 2)

    return {
        "total_grammage_standard_unit": total_std,
        "standard_unit": std_unit,
        "pack_count": pack_count,
        "per_unit_size": per_unit_std,
        "grammage_parse_status": "parsed"
    }
