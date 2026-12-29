from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd

from database.db import db_session
from utils.helpers import format_inr

DEFAULT_CLASSIFICATION_CONFIG = {
    "decline_pct_threshold": -20.0,   # MoM drop <= -20% triggers DECLINING
    "inactive_zero_months": 2,        # >= 2 recent months without positive billing -> INACTIVE
    "min_history_months": 2,          # < 2 recorded months -> NEW / UNESTABLISHED
}


@dataclass
class OutletBillingMetrics:
    outlet_id: str
    total_billing: float
    total_units: int
    latest_month: Optional[str]
    latest_billing: Optional[float]
    previous_month: Optional[str]
    previous_billing: Optional[float]
    avg_monthly_billing: float
    highest_month: Optional[str]
    highest_billing: float
    lowest_month: Optional[str]
    lowest_billing: float
    mom_change: Optional[float]
    mom_pct_change: Optional[float]
    consecutive_zero_months: int
    positive_months: int
    recorded_months: int
    classification: str
    insights: List[str]


def get_all_billing_months(db_path: Path | str | None = None) -> List[str]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT DISTINCT billing_month FROM billing ORDER BY billing_month ASC"
        ).fetchall()
    return [r[0] for r in rows]


def compute_outlet_billing_metrics(
    outlet_id: str,
    all_months: List[str],
    df_outlet_billing: pd.DataFrame,
    config: Optional[Dict] = None,
) -> OutletBillingMetrics:
    cfg = {**DEFAULT_CLASSIFICATION_CONFIG, **(config or {})}

    if df_outlet_billing.empty or not all_months:
        return OutletBillingMetrics(
            outlet_id=outlet_id,
            total_billing=0.0,
            total_units=0,
            latest_month=all_months[-1] if all_months else None,
            latest_billing=None,
            previous_month=all_months[-2] if len(all_months) >= 2 else None,
            previous_billing=None,
            avg_monthly_billing=0.0,
            highest_month=None,
            highest_billing=0.0,
            lowest_month=None,
            lowest_billing=0.0,
            mom_change=None,
            mom_pct_change=None,
            consecutive_zero_months=len(all_months),
            positive_months=0,
            recorded_months=0,
            classification="NEW / UNESTABLISHED",
            insights=["No billing records found in the available 6-month window."],
        )

    month_map = {
        row["billing_month"]: float(row["billing_amount"])
        for _, row in df_outlet_billing.iterrows()
    }
    total_billing = float(df_outlet_billing["billing_amount"].sum())
    total_units = int(df_outlet_billing["units"].sum())
    recorded_months = len(df_outlet_billing)
    positive_rows = df_outlet_billing[df_outlet_billing["billing_amount"] > 0]
    positive_months = len(positive_rows)
    avg_monthly_billing = total_billing / recorded_months if recorded_months > 0 else 0.0

    idx_max = df_outlet_billing["billing_amount"].idxmax()
    idx_min = df_outlet_billing["billing_amount"].idxmin()
    highest_month = str(df_outlet_billing.loc[idx_max, "billing_month"])
    highest_billing = float(df_outlet_billing.loc[idx_max, "billing_amount"])
    lowest_month = str(df_outlet_billing.loc[idx_min, "billing_month"])
    lowest_billing = float(df_outlet_billing.loc[idx_min, "billing_amount"])

    latest_m = all_months[-1]
    prev_m = all_months[-2] if len(all_months) >= 2 else None

    # Distinguish missing vs explicit 0
    latest_val = month_map.get(latest_m, None)
    prev_val = month_map.get(prev_m, None) if prev_m else None

    mom_change = None
    mom_pct_change = None
    if latest_val is not None and prev_val is not None:
        mom_change = latest_val - prev_val
        if prev_val > 0:
            mom_pct_change = (mom_change / prev_val) * 100.0

    # Consecutive recent months without positive billing (from latest_m backwards)
    consecutive_zero = 0
    for m in reversed(all_months):
        val = month_map.get(m, None)
        if val is None or val <= 0:
            consecutive_zero += 1
        else:
            break

    # Classification
    if recorded_months < cfg["min_history_months"] and (latest_val is None or latest_val <= 0):
        classification = "NEW / UNESTABLISHED"
    elif consecutive_zero >= cfg["inactive_zero_months"]:
        classification = "INACTIVE"
    elif latest_val is not None and latest_val > 0:
        if mom_pct_change is not None and mom_pct_change <= cfg["decline_pct_threshold"]:
            classification = "DECLINING"
        else:
            classification = "ACTIVE"
    else:
        classification = "INACTIVE"

    # Data-backed insights
    insights: List[str] = []
    if consecutive_zero >= 2:
        insights.append(f"No positive billing recorded in the latest {consecutive_zero} available months.")
    if mom_pct_change is not None:
        if mom_pct_change <= cfg["decline_pct_threshold"]:
            insights.append(f"Billing declined by {abs(mom_pct_change):.1f}% in {latest_m} compared to {prev_m}.")
        elif mom_pct_change >= 20.0:
            insights.append(f"Billing grew by {mom_pct_change:.1f}% in {latest_m} compared to {prev_m}.")
    if positive_months >= 3 and classification == "INACTIVE":
        insights.append(
            f"Historically active ({positive_months} positive months, avg {format_inr(avg_monthly_billing)}/mo) but currently inactive."
        )
    if not insights:
        insights.append(f"Recorded {positive_months} positive billing month(s) with {format_inr(total_billing)} total.")

    return OutletBillingMetrics(
        outlet_id=outlet_id,
        total_billing=total_billing,
        total_units=total_units,
        latest_month=latest_m,
        latest_billing=latest_val,
        previous_month=prev_m,
        previous_billing=prev_val,
        avg_monthly_billing=avg_monthly_billing,
        highest_month=highest_month,
        highest_billing=highest_billing,
        lowest_month=lowest_month,
        lowest_billing=lowest_billing,
        mom_change=mom_change,
        mom_pct_change=mom_pct_change,
        consecutive_zero_months=consecutive_zero,
        positive_months=positive_months,
        recorded_months=recorded_months,
        classification=classification,
        insights=insights,
    )


def get_all_outlet_billing_metrics(
    db_path: Path | str | None = None,
    config: Optional[Dict] = None,
) -> Dict[str, OutletBillingMetrics]:
    all_months = get_all_billing_months(db_path)
    with db_session(db_path) as conn:
        outlet_ids = [r[0] for r in conn.execute("SELECT outlet_id FROM outlets").fetchall()]
        df_bill = pd.read_sql_query(
            "SELECT outlet_id, billing_month, units, billing_amount FROM billing", conn
        )

    grouped = {oid: grp for oid, grp in df_bill.groupby("outlet_id")} if not df_bill.empty else {}
    return {
        oid: compute_outlet_billing_metrics(
            oid, all_months, grouped.get(oid, pd.DataFrame()), config
        )
        for oid in outlet_ids
    }
