from __future__ import annotations

from pathlib import Path
from typing import Dict, List
import pandas as pd

from database.db import db_session, init_db
from utils.helpers import normalize_territory, parse_mixed_date, clean_phone, now_iso
from utils.validators import validate_coordinates

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DEFAULT_CHECKLISTS: Dict[str, List[tuple[str, int]]] = {
    "General Trade": [
        ("Reviewed previous month's billing performance with owner", 1),
        ("Checked iPhone stock availability & display visibility", 1),
        ("Discussed current consumer schemes & margin support", 1),
        ("Reviewed pending payment / credit days status", 1),
        ("Confirmed next order quantity & follow-up date", 1),
    ],
    "Mobile Specialist": [
        ("Reviewed 6-month iPhone billing trend & model mix", 1),
        ("Audited Apple demo unit & in-store merchandising norms", 1),
        ("Discussed competitor offers & customer objections", 1),
        ("Reviewed pending collections & credit terms", 1),
        ("Agreed on next replenishment order & follow-up", 1),
    ],
    "Premium Reseller": [
        ("Reviewed flagship vs base iPhone sell-through & billing", 1),
        ("Verified Apple brand guidelines & premium display compliance", 1),
        ("Discussed upcoming launch / promotional allocation", 1),
        ("Reconciled collections & credit limits", 1),
        ("Aligned on monthly target & next review date", 1),
    ],
    "Multi-Yard": [
        ("Reviewed multi-branch billing & stock movement", 1),
        ("Checked branch-level stockouts & transfer needs", 1),
        ("Discussed volume slab schemes & margin structure", 1),
        ("Reviewed pending payments across branches", 1),
        ("Confirmed consolidated next order & follow-up", 1),
    ],
    "Default": [
        ("Reviewed previous month's billing performance", 1),
        ("Discussed business challenges with outlet owner", 1),
        ("Discussed promotional schemes & business support", 1),
        ("Reviewed pending payments, if applicable", 1),
        ("Discussed next order & follow-up action", 1),
    ],
}

REQUIRED_COLUMNS = {
    "bdms.csv": {"BDM Code", "Name", "Territory"},
    "outlets.csv": {"Outlet Code", "Outlet Name", "Type", "Town"},
    "billing-monthly.csv": {"Outlet Code", "Month", "Units", "Value"},
    "visit-log.csv": {"Visit ID", "BDM Code", "Outlet Code", "Visit Date"},
}


def seed_checklist_config(db_path: Path | str | None = None) -> None:
    with db_session(db_path) as conn:
        for outlet_type, questions in DEFAULT_CHECKLISTS.items():
            for idx, (question, is_req) in enumerate(questions, start=1):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO outlet_checklist_config
                    (outlet_type, question, is_required, display_order)
                    VALUES (?, ?, ?, ?)
                    """,
                    (outlet_type, question, is_req, idx),
                )


def _log_warning(conn, source_file: str, row_ref: str, msg: str) -> None:
    conn.execute(
        """
        INSERT INTO import_warnings (source_file, row_ref, warning_message, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (source_file, row_ref, msg, now_iso()),
    )


def import_all_csvs(
    data_dir: Path | str | None = None,
    db_path: Path | str | None = None,
    force_reimport_warnings: bool = False,
) -> Dict[str, int]:
    """Idempotently import all 4 CSVs into SQLite. Returns summary counts."""
    init_db(db_path)
    seed_checklist_config(db_path)

    d_dir = Path(data_dir) if data_dir else DATA_DIR
    summary = {"bdms": 0, "outlets": 0, "billing": 0, "imported_visits": 0, "warnings": 0}

    with db_session(db_path) as conn:
        existing_bdms = conn.execute("SELECT COUNT(*) FROM bdms").fetchone()[0]
        if existing_bdms > 0 and not force_reimport_warnings:
            # Already imported; return current counts without duplicating warnings
            summary["bdms"] = existing_bdms
            summary["outlets"] = conn.execute("SELECT COUNT(*) FROM outlets").fetchone()[0]
            summary["billing"] = conn.execute("SELECT COUNT(*) FROM billing").fetchone()[0]
            summary["imported_visits"] = conn.execute("SELECT COUNT(*) FROM imported_visits").fetchone()[0]
            summary["warnings"] = conn.execute("SELECT COUNT(*) FROM import_warnings").fetchone()[0]
            return summary

        if force_reimport_warnings:
            conn.execute("DELETE FROM import_warnings")

        # 1. BDMs
        bdms_path = d_dir / "bdms.csv"
        if bdms_path.exists():
            df_bdm = pd.read_csv(bdms_path, dtype=str)
            missing_cols = REQUIRED_COLUMNS["bdms.csv"] - set(df_bdm.columns)
            if missing_cols:
                raise ValueError(f"bdms.csv missing required columns: {missing_cols}")

            territory_to_bdm: Dict[str, str] = {}
            for idx, row in df_bdm.iterrows():
                bdm_id = str(row.get("BDM Code", "")).strip()
                bdm_name = str(row.get("Name", "")).strip()
                territory = normalize_territory(row.get("Territory"))
                phone = clean_phone(row.get("Phone"))
                joined = parse_mixed_date(row.get("Joined"))
                if not bdm_id or bdm_id.lower() == "nan":
                    _log_warning(conn, "bdms.csv", f"row {idx+2}", "Missing BDM Code; skipped.")
                    summary["warnings"] += 1
                    continue
                if not phone:
                    _log_warning(conn, "bdms.csv", bdm_id, "Missing or invalid BDM phone number.")
                    summary["warnings"] += 1
                conn.execute(
                    """
                    INSERT OR IGNORE INTO bdms (bdm_id, bdm_name, territory, phone, joined_date)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (bdm_id, bdm_name, territory, phone, joined),
                )
                territory_to_bdm[territory.lower()] = bdm_id
                summary["bdms"] += 1
        else:
            territory_to_bdm = {}
            _log_warning(conn, "bdms.csv", "FILE", "bdms.csv not found.")
            summary["warnings"] += 1

        # 2. Outlets
        outlets_path = d_dir / "outlets.csv"
        valid_outlet_ids = set()
        if outlets_path.exists():
            df_out = pd.read_csv(outlets_path, dtype=str)
            missing_cols = REQUIRED_COLUMNS["outlets.csv"] - set(df_out.columns)
            if missing_cols:
                raise ValueError(f"outlets.csv missing required columns: {missing_cols}")

            seen_outlets = set()
            for idx, row in df_out.iterrows():
                outlet_id = str(row.get("Outlet Code", "")).strip()
                if not outlet_id or outlet_id.lower() == "nan":
                    _log_warning(conn, "outlets.csv", f"row {idx+2}", "Missing Outlet Code; skipped.")
                    summary["warnings"] += 1
                    continue
                if outlet_id in seen_outlets:
                    _log_warning(conn, "outlets.csv", outlet_id, "Duplicate Outlet Code in CSV; skipped duplicate.")
                    summary["warnings"] += 1
                    continue
                seen_outlets.add(outlet_id)

                raw_name = row.get("Outlet Name")
                outlet_name = str(raw_name).strip() if pd.notna(raw_name) and str(raw_name).strip() else ""
                if not outlet_name:
                    outlet_name = f"Unnamed Outlet ({outlet_id})"
                    _log_warning(conn, "outlets.csv", outlet_id, "Missing Outlet Name; using fallback label.")
                    summary["warnings"] += 1

                raw_type = row.get("Type")
                outlet_type = str(raw_type).strip() if pd.notna(raw_type) and str(raw_type).strip() else "General Trade"

                town_raw = str(row.get("Town", "")).strip() if pd.notna(row.get("Town")) else ""
                territory = normalize_territory(town_raw)
                bdm_id = territory_to_bdm.get(territory.lower())
                if not bdm_id:
                    _log_warning(conn, "outlets.csv", outlet_id, f"No BDM mapped for territory '{territory}'.")
                    summary["warnings"] += 1

                owner_name = str(row.get("Owner Name", "")).strip() if pd.notna(row.get("Owner Name")) else None
                phone = clean_phone(row.get("Phone"))
                onboarded = parse_mixed_date(row.get("Onboarded"))
                credit_days = str(row.get("Credit Days", "")).strip() if pd.notna(row.get("Credit Days")) else None
                source_status = str(row.get("Status", "")).strip().title() if pd.notna(row.get("Status")) and str(row.get("Status")).strip() else "Unknown"

                lat, lon = None, None
                try:
                    if pd.notna(row.get("Latitude")) and pd.notna(row.get("Longitude")):
                        lat_c = float(row.get("Latitude"))
                        lon_c = float(row.get("Longitude"))
                        if validate_coordinates(lat_c, lon_c):
                            lat, lon = lat_c, lon_c
                except (TypeError, ValueError):
                    _log_warning(conn, "outlets.csv", outlet_id, "Invalid Latitude/Longitude format.")
                    summary["warnings"] += 1

                conn.execute(
                    """
                    INSERT OR IGNORE INTO outlets
                    (outlet_id, outlet_name, outlet_type, town_raw, territory, bdm_id,
                     owner_name, phone, onboarded_date, credit_days, latitude, longitude, source_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        outlet_id, outlet_name, outlet_type, town_raw, territory, bdm_id,
                        owner_name, phone, onboarded, credit_days, lat, lon, source_status,
                    ),
                )
                valid_outlet_ids.add(outlet_id)
                summary["outlets"] += 1
        else:
            _log_warning(conn, "outlets.csv", "FILE", "outlets.csv not found.")
            summary["warnings"] += 1

        # 3. Billing
        billing_path = d_dir / "billing-monthly.csv"
        if billing_path.exists():
            df_bill = pd.read_csv(billing_path, dtype=str)
            missing_cols = REQUIRED_COLUMNS["billing-monthly.csv"] - set(df_bill.columns)
            if missing_cols:
                raise ValueError(f"billing-monthly.csv missing required columns: {missing_cols}")

            for idx, row in df_bill.iterrows():
                outlet_id = str(row.get("Outlet Code", "")).strip()
                month = str(row.get("Month", "")).strip()
                if outlet_id not in valid_outlet_ids:
                    _log_warning(conn, "billing-monthly.csv", f"{outlet_id}/{month}", "Outlet Code not found in outlets.csv; skipped.")
                    summary["warnings"] += 1
                    continue
                try:
                    units = int(float(row.get("Units", 0))) if pd.notna(row.get("Units")) else 0
                    amount = float(row.get("Value", 0)) if pd.notna(row.get("Value")) else 0.0
                    if units < 0 or amount < 0:
                        _log_warning(conn, "billing-monthly.csv", f"{outlet_id}/{month}", "Negative billing units or value; skipped.")
                        summary["warnings"] += 1
                        continue
                except (TypeError, ValueError):
                    _log_warning(conn, "billing-monthly.csv", f"{outlet_id}/{month}", "Invalid numeric billing value; skipped.")
                    summary["warnings"] += 1
                    continue

                conn.execute(
                    """
                    INSERT OR IGNORE INTO billing (outlet_id, billing_month, units, billing_amount)
                    VALUES (?, ?, ?, ?)
                    """,
                    (outlet_id, month, units, amount),
                )
                summary["billing"] += 1

        # 4. Historical Visit Log
        visits_path = d_dir / "visit-log.csv"
        if visits_path.exists():
            df_vis = pd.read_csv(visits_path, dtype=str)
            missing_cols = REQUIRED_COLUMNS["visit-log.csv"] - set(df_vis.columns)
            if missing_cols:
                raise ValueError(f"visit-log.csv missing required columns: {missing_cols}")

            valid_bdms = {r[0] for r in conn.execute("SELECT bdm_id FROM bdms").fetchall()}
            for idx, row in df_vis.iterrows():
                visit_id = str(row.get("Visit ID", "")).strip()
                bdm_id = str(row.get("BDM Code", "")).strip()
                outlet_id = str(row.get("Outlet Code", "")).strip()
                if not visit_id or outlet_id not in valid_outlet_ids or bdm_id not in valid_bdms:
                    _log_warning(conn, "visit-log.csv", visit_id or f"row {idx+2}", "Unmatched BDM Code or Outlet Code; skipped.")
                    summary["warnings"] += 1
                    continue

                visit_date = parse_mixed_date(row.get("Visit Date"))
                if not visit_date:
                    _log_warning(conn, "visit-log.csv", visit_id, "Invalid Visit Date; skipped.")
                    summary["warnings"] += 1
                    continue

                check_in = str(row.get("Check In", "")).strip() if pd.notna(row.get("Check In")) else None
                dur = None
                if pd.notna(row.get("Duration (mins)")) and str(row.get("Duration (mins)")).strip():
                    try:
                        dur = int(float(row.get("Duration (mins)")))
                    except ValueError:
                        dur = None
                purpose = str(row.get("Purpose", "")).strip() if pd.notna(row.get("Purpose")) else None
                remarks = str(row.get("Remarks", "")).strip() if pd.notna(row.get("Remarks")) else None
                bdm_name = str(row.get("BDM Name", "")).strip() if pd.notna(row.get("BDM Name")) else None
                outlet_name = str(row.get("Outlet Name", "")).strip() if pd.notna(row.get("Outlet Name")) else None

                conn.execute(
                    """
                    INSERT OR IGNORE INTO imported_visits
                    (visit_id, bdm_id, bdm_name, outlet_id, outlet_name, visit_date, check_in, duration_mins, purpose, remarks)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (visit_id, bdm_id, bdm_name, outlet_id, outlet_name, visit_date, check_in, dur, purpose, remarks),
                )
                summary["imported_visits"] += 1

    return summary
