from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Optional

from database.db import db_session
from services.billing_service import OutletBillingMetrics

DEFAULT_PRIORITY_WEIGHTS = {
    "inactivity_max": 35.0,       # Consecutive zero/missing recent months
    "decline_max": 25.0,          # MoM billing drop
    "historical_value_max": 20.0, # Historical avg billing contribution
    "visit_recency_max": 20.0,    # Days since last recorded visit
}


@dataclass
class OutletPriority:
    outlet_id: str
    score: float
    tier: str  # HIGH, MEDIUM, LOW
    reasons: List[str]
    last_visit_date: Optional[str]
    days_since_visit: Optional[int]


def calculate_priority(
    metrics: OutletBillingMetrics,
    last_visit_date: Optional[str],
    reference_date: Optional[date] = None,
    weights: Optional[Dict[str, float]] = None,
) -> OutletPriority:
    w = {**DEFAULT_PRIORITY_WEIGHTS, **(weights or {})}
    ref = reference_date or date.today()
    score = 0.0
    reasons: List[str] = []

    # 1. Inactivity
    if metrics.consecutive_zero_months > 0:
        inactivity_pts = min(w["inactivity_max"], metrics.consecutive_zero_months * 9.0)
        score += inactivity_pts
        reasons.append(f"No positive billing in last {metrics.consecutive_zero_months} month(s)")

    # 2. Recent billing decline
    if metrics.mom_pct_change is not None and metrics.mom_pct_change < 0:
        drop = abs(metrics.mom_pct_change)
        decline_pts = min(w["decline_max"], (drop / 50.0) * w["decline_max"])
        score += decline_pts
        if drop >= 15.0:
            reasons.append(f"Billing declined by {drop:.0f}% MoM")

    # 3. Historical billing contribution (cap at ₹25L/mo avg for full 20 pts)
    if metrics.avg_monthly_billing > 0:
        val_pts = min(w["historical_value_max"], (metrics.avg_monthly_billing / 2_500_000.0) * w["historical_value_max"])
        score += val_pts
        if metrics.avg_monthly_billing >= 500_000 and metrics.classification in ("INACTIVE", "DECLINING"):
            reasons.append("Historically high-billing outlet needing retention")

    # 4. Time since last recorded visit
    days_since: Optional[int] = None
    if last_visit_date:
        try:
            lv = datetime.strptime(last_visit_date[:10], "%Y-%m-%d").date()
            days_since = max(0, (ref - lv).days)
            recency_pts = min(w["visit_recency_max"], (days_since / 45.0) * w["visit_recency_max"])
            score += recency_pts
            if days_since >= 30:
                reasons.append(f"No visit recorded in {days_since} days")
        except ValueError:
            score += w["visit_recency_max"]
            reasons.append("Last visit date invalid")
    else:
        score += w["visit_recency_max"]
        reasons.append("No visit history recorded")

    score = round(min(100.0, score), 1)
    if score >= 60.0:
        tier = "HIGH"
    elif score >= 35.0:
        tier = "MEDIUM"
    else:
        tier = "LOW"

    if not reasons:
        reasons.append("Active outlet with recent visit coverage")

    return OutletPriority(
        outlet_id=metrics.outlet_id,
        score=score,
        tier=tier,
        reasons=reasons,
        last_visit_date=last_visit_date,
        days_since_visit=days_since,
    )


def get_last_visit_dates(db_path: Path | str | None = None) -> Dict[str, str]:
    """Return latest visit_date per outlet across both imported_visits and app visits."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT outlet_id, MAX(vdate) AS last_date
            FROM (
                SELECT outlet_id, visit_date AS vdate FROM imported_visits
                UNION ALL
                SELECT outlet_id, visit_date AS vdate FROM visits WHERE visit_status = 'COMPLETED'
            )
            GROUP BY outlet_id
            """
        ).fetchall()
    return {r["outlet_id"]: r["last_date"] for r in rows if r["last_date"]}
