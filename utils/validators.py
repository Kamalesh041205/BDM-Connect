from __future__ import annotations

from datetime import date
from typing import Optional, Tuple


def validate_non_negative_amount(value: Optional[float], field_name: str) -> Tuple[bool, str]:
    if value is None:
        return True, ""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return False, f"{field_name} must be a valid number."
    if num < 0:
        return False, f"{field_name} cannot be negative."
    return True, ""


def validate_followup_date(
    followup_required: bool,
    followup_date: Optional[date],
    visit_date: date,
) -> Tuple[bool, str]:
    if not followup_required:
        return True, ""
    if followup_date is None:
        return False, "Please select a follow-up date."
    if followup_date < visit_date:
        return False, "Follow-up date cannot be earlier than the visit date."
    return True, ""


def validate_coordinates(lat: Optional[float], lon: Optional[float]) -> bool:
    if lat is None or lon is None:
        return False
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return False
    return -90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0
