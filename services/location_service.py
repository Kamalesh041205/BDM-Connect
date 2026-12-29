from __future__ import annotations

import math
from typing import Optional, Tuple


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in meters between two GPS coordinates."""
    r = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def evaluate_verification_status(
    location_status: str,
    qr_confirmed: bool,
    distance_meters: Optional[float] = None,
) -> Tuple[str, str]:
    """
    Return (verification_status_code, human_readable_label).
    Honest verification: never claims GPS alone proves a conversation happened.
    """
    if qr_confirmed and location_status == "CAPTURED":
        return "QR_AND_GPS", "Outlet QR confirmed + Location captured"
    if qr_confirmed:
        return "QR_CONFIRMED", "Outlet QR confirmed"
    if location_status == "CAPTURED":
        if distance_meters is not None and distance_meters > 500:
            return "LOCATION_CAPTURED_FAR", f"Location captured ({distance_meters:.0f}m from outlet pin)"
        return "LOCATION_CAPTURED", "Location captured"
    return "MANUAL_FALLBACK", "Manual location fallback"
