from datetime import date, timedelta
import pandas as pd
import pytest

from services.billing_service import compute_outlet_billing_metrics
from services.data_import_service import import_all_csvs
from services.priority_service import calculate_priority
from services.visit_service import (
    complete_visit,
    get_in_progress_visit,
    get_visit_checklist,
    save_checklist_responses,
    save_visit_outcomes,
    start_visit,
)
from utils.validators import validate_followup_date, validate_non_negative_amount


def test_idempotent_csv_import(tmp_path):
    db_file = tmp_path / "test.db"
    s1 = import_all_csvs(db_path=db_file)
    assert s1["bdms"] == 12
    assert s1["outlets"] > 0
    assert s1["billing"] > 0

    # Re-running import should not duplicate records
    s2 = import_all_csvs(db_path=db_file)
    assert s2["bdms"] == s1["bdms"]
    assert s2["outlets"] == s1["outlets"]
    assert s2["billing"] == s1["billing"]


def test_billing_classification_and_priority():
    months = ["2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07"]

    # Declining outlet (>20% drop)
    df_dec = pd.DataFrame(
        [
            {"billing_month": "2026-06", "units": 10, "billing_amount": 1_000_000.0},
            {"billing_month": "2026-07", "units": 5, "billing_amount": 500_000.0},
        ]
    )
    m_dec = compute_outlet_billing_metrics("OA_DEC", months, df_dec)
    assert m_dec.classification == "DECLINING"
    assert m_dec.mom_pct_change == pytest.approx(-50.0)

    # Inactive outlet (2+ recent zero/missing months)
    df_inact = pd.DataFrame(
        [
            {"billing_month": "2026-02", "units": 10, "billing_amount": 800_000.0},
            {"billing_month": "2026-03", "units": 10, "billing_amount": 800_000.0},
            {"billing_month": "2026-04", "units": 10, "billing_amount": 800_000.0},
        ]
    )
    m_inact = compute_outlet_billing_metrics("OA_INACT", months, df_inact)
    assert m_inact.classification == "INACTIVE"
    assert m_inact.consecutive_zero_months == 3

    prio = calculate_priority(m_inact, last_visit_date="2026-05-01", reference_date=date(2026, 7, 30))
    assert prio.tier in ("HIGH", "MEDIUM")
    assert prio.score >= 50.0
    assert len(prio.reasons) >= 2


def test_visit_workflow_end_to_end(tmp_path):
    db_file = tmp_path / "visit_test.db"
    import_all_csvs(db_path=db_file)

    vid = start_visit("BDM006", "OA0001", latitude=10.795, longitude=79.101, location_accuracy=15.0, qr_confirmed=True, db_path=db_file)
    assert vid.startswith("APP-")

    in_prog = get_in_progress_visit("BDM006", db_path=db_file)
    assert in_prog is not None
    assert in_prog["visit_id"] == vid

    # Cannot complete before required checklist items are answered
    with pytest.raises(ValueError):
        complete_visit(vid, db_path=db_file)

    chk = get_visit_checklist(vid, db_path=db_file)
    assert len(chk) <= 5
    for item in chk:
        item["answer"] = True
        item["notes"] = "Verified"
    save_checklist_responses(vid, chk, db_path=db_file)

    save_visit_outcomes(
        vid,
        {
            "issue_category": "No major issue",
            "order_received": True,
            "order_amount": 150000.0,
            "payment_collected": True,
            "payment_amount": 100000.0,
            "followup_required": True,
            "followup_date": (date.today() + timedelta(days=3)).isoformat(),
        },
        db_path=db_file,
    )

    res = complete_visit(vid, db_path=db_file)
    assert res["visit_id"] == vid
    assert get_in_progress_visit("BDM006", db_path=db_file) is None

    # Duplicate completion prevented
    with pytest.raises(ValueError):
        complete_visit(vid, db_path=db_file)


def test_validators():
    ok, _ = validate_non_negative_amount(-100, "Order Amount")
    assert not ok
    ok, _ = validate_non_negative_amount(5000, "Order Amount")
    assert ok

    today = date.today()
    ok, _ = validate_followup_date(True, today - timedelta(days=1), today)
    assert not ok
    ok, _ = validate_followup_date(True, today + timedelta(days=1), today)
    assert ok
