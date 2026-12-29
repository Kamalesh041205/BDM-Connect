from __future__ import annotations

import re
from datetime import datetime, date
from typing import Optional

TOWN_TO_TERRITORY = {
    "chennai": "Chennai",
    "madras": "Chennai",
    "madurai": "Madurai",
    "mdu": "Madurai",
    "karur": "Karur",
    "tirupur": "Tirupur",
    "tiruppur": "Tirupur",
    "vellore": "Vellore",
    "thanjavur": "Thanjavur",
    "tanjore": "Thanjavur",
    "dindigul": "Dindigul",
    "coimbatore": "Coimbatore",
    "cbe": "Coimbatore",
    "trichy": "Trichy",
    "tiruchirappalli": "Trichy",
    "tirunelveli": "Tirunelveli",
    "nellai": "Tirunelveli",
    "erode": "Erode",
    "salem": "Salem",
}


def normalize_territory(town: Optional[str]) -> str:
    if not town or not str(town).strip():
        return "Unknown"
    cleaned = str(town).strip().lower()
    return TOWN_TO_TERRITORY.get(cleaned, str(town).strip().title())


def parse_mixed_date(val: Optional[str]) -> Optional[str]:
    """Parse mixed date formats into ISO YYYY-MM-DD string, or None if invalid."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "null"):
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%y", "%d-%b-%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def clean_phone(val: Optional[str]) -> Optional[str]:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s in ("0", "nan", "None"):
        return None
    digits = re.sub(r"\D", "", s)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 10:
        return digits
    return s


def format_inr(amount: Optional[float]) -> str:
    if amount is None:
        return "₹0"
    val = float(amount)
    if abs(val) >= 1_00_00_000:
        return f"₹{val / 1_00_00_000:.2f} Cr"
    if abs(val) >= 1_00_000:
        return f"₹{val / 1_00_000:.2f} L"
    return f"₹{val:,.0f}"


def today_iso() -> str:
    return date.today().isoformat()


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
