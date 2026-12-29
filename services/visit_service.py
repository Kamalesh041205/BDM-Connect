from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from database.db import db_session
from services.location_service import haversine_meters, evaluate_verification_status
from utils.helpers import today_iso, now_iso
from utils.validators import validate_coordinates


def get_checklist_for_outlet_type(outlet_type: str, db_path: Path | str | None = None) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT question, is_required, display_order
            FROM outlet_checklist_config
            WHERE outlet_type = ?
            ORDER BY display_order ASC
            LIMIT 5
            """,
            (outlet_type,),
        ).fetchall()
        if not rows:
            rows = conn.execute(
                """
                SELECT question, is_required, display_order
                FROM outlet_checklist_config
                WHERE outlet_type = 'Default'
                ORDER BY display_order ASC
                LIMIT 5
                """
            ).fetchall()
    return [dict(r) for r in rows]


def get_visit_plans(bdm_id: str, visit_date: Optional[str] = None, db_path: Path | str | None = None) -> List[Dict[str, Any]]:
    vdate = visit_date or today_iso()
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT vp.plan_id, vp.bdm_id, vp.visit_date, vp.outlet_id, vp.status, vp.created_at,
                   o.outlet_name, o.outlet_type, o.territory, o.latitude, o.longitude
            FROM visit_plans vp
            JOIN outlets o ON vp.outlet_id = o.outlet_id
            WHERE vp.bdm_id = ? AND vp.visit_date = ? AND vp.status != 'REMOVED'
            ORDER BY vp.created_at ASC
            """,
            (bdm_id, vdate),
        ).fetchall()
    return [dict(r) for r in rows]


def add_to_visit_plan(bdm_id: str, outlet_id: str, visit_date: Optional[str] = None, db_path: Path | str | None = None) -> None:
    vdate = visit_date or today_iso()
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO visit_plans (bdm_id, visit_date, outlet_id, status, created_at)
            VALUES (?, ?, ?, 'PLANNED', ?)
            ON CONFLICT(bdm_id, visit_date, outlet_id)
            DO UPDATE SET status = 'PLANNED'
            """,
            (bdm_id, vdate, outlet_id, now_iso()),
        )


def remove_from_visit_plan(plan_id: int, db_path: Path | str | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute("UPDATE visit_plans SET status = 'REMOVED' WHERE plan_id = ?", (plan_id,))


def mark_plan_completed(bdm_id: str, outlet_id: str, visit_date: Optional[str] = None, db_path: Path | str | None = None) -> None:
    vdate = visit_date or today_iso()
    with db_session(db_path) as conn:
        conn.execute(
            """
            UPDATE visit_plans
            SET status = 'COMPLETED'
            WHERE bdm_id = ? AND outlet_id = ? AND visit_date = ? AND status = 'PLANNED'
            """,
            (bdm_id, outlet_id, vdate),
        )


def get_in_progress_visit(bdm_id: str, db_path: Path | str | None = None) -> Optional[Dict[str, Any]]:
    with db_session(db_path) as conn:
        row = conn.execute(
            """
            SELECT v.*, o.outlet_name, o.outlet_type, o.territory, o.latitude AS outlet_lat, o.longitude AS outlet_lon
            FROM visits v
            JOIN outlets o ON v.outlet_id = o.outlet_id
            WHERE v.bdm_id = ? AND v.visit_status = 'IN_PROGRESS'
            ORDER BY v.start_time DESC
            LIMIT 1
            """,
            (bdm_id,),
        ).fetchone()
    return dict(row) if row else None


def start_visit(
    bdm_id: str,
    outlet_id: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    location_accuracy: Optional[float] = None,
    qr_confirmed: bool = False,
    db_path: Path | str | None = None,
) -> str:
    visit_id = f"APP-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:5].upper()}"
    vdate = today_iso()
    start_ts = now_iso()

    with db_session(db_path) as conn:
        outlet = conn.execute(
            "SELECT outlet_type, latitude, longitude FROM outlets WHERE outlet_id = ?",
            (outlet_id,),
        ).fetchone()
        if not outlet:
            raise ValueError(f"Outlet {outlet_id} not found.")

        loc_status = "CAPTURED" if validate_coordinates(latitude, longitude) else "UNAVAILABLE"
        loc_ts = start_ts if loc_status == "CAPTURED" else None
        dist_m = None
        if loc_status == "CAPTURED" and validate_coordinates(outlet["latitude"], outlet["longitude"]):
            dist_m = haversine_meters(latitude, longitude, outlet["latitude"], outlet["longitude"])

        ver_status, _ = evaluate_verification_status(loc_status, qr_confirmed, dist_m)

        conn.execute(
            """
            INSERT INTO visits (
                visit_id, outlet_id, bdm_id, visit_date, start_time,
                latitude, longitude, location_accuracy, location_captured_at,
                location_status, distance_meters, qr_confirmed, verification_status, visit_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'IN_PROGRESS')
            """,
            (
                visit_id, outlet_id, bdm_id, vdate, start_ts,
                latitude, longitude, location_accuracy, loc_ts,
                loc_status, dist_m, 1 if qr_confirmed else 0, ver_status,
            ),
        )

        checklist_items = get_checklist_for_outlet_type(outlet["outlet_type"], db_path)
        for item in checklist_items:
            conn.execute(
                """
                INSERT INTO visit_checklist (visit_id, question, answer, notes, is_required, display_order)
                VALUES (?, ?, 0, '', ?, ?)
                """,
                (visit_id, item["question"], item["is_required"], item["display_order"]),
            )

    return visit_id


def get_visit_checklist(visit_id: str, db_path: Path | str | None = None) -> List[Dict[str, Any]]:
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, visit_id, question, answer, notes, is_required, display_order
            FROM visit_checklist
            WHERE visit_id = ?
            ORDER BY display_order ASC
            """,
            (visit_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def save_checklist_responses(
    visit_id: str,
    responses: List[Dict[str, Any]],
    db_path: Path | str | None = None,
) -> None:
    with db_session(db_path) as conn:
        for item in responses:
            conn.execute(
                """
                UPDATE visit_checklist
                SET answer = ?, notes = ?
                WHERE visit_id = ? AND display_order = ?
                """,
                (1 if item.get("answer") else 0, item.get("notes", ""), visit_id, item["display_order"]),
            )


def update_visit_verification(
    visit_id: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    location_accuracy: Optional[float] = None,
    qr_confirmed: Optional[bool] = None,
    db_path: Path | str | None = None,
) -> None:
    with db_session(db_path) as conn:
        v = conn.execute(
            """
            SELECT v.*, o.latitude AS outlet_lat, o.longitude AS outlet_lon
            FROM visits v
            JOIN outlets o ON v.outlet_id = o.outlet_id
            WHERE v.visit_id = ?
            """,
            (visit_id,),
        ).fetchone()
        if not v:
            return

        lat = latitude if validate_coordinates(latitude, longitude) else v["latitude"]
        lon = longitude if validate_coordinates(latitude, longitude) else v["longitude"]
        acc = location_accuracy if location_accuracy is not None else v["location_accuracy"]
        loc_status = "CAPTURED" if validate_coordinates(lat, lon) else "UNAVAILABLE"
        loc_ts = now_iso() if loc_status == "CAPTURED" else v["location_captured_at"]
        qr = bool(qr_confirmed) if qr_confirmed is not None else bool(v["qr_confirmed"])

        dist_m = v["distance_meters"]
        if loc_status == "CAPTURED" and validate_coordinates(v["outlet_lat"], v["outlet_lon"]):
            dist_m = haversine_meters(lat, lon, v["outlet_lat"], v["outlet_lon"])

        ver_status, _ = evaluate_verification_status(loc_status, qr, dist_m)

        conn.execute(
            """
            UPDATE visits
            SET latitude = ?, longitude = ?, location_accuracy = ?, location_captured_at = ?,
                location_status = ?, distance_meters = ?, qr_confirmed = ?, verification_status = ?
            WHERE visit_id = ?
            """,
            (lat, lon, acc, loc_ts, loc_status, dist_m, 1 if qr else 0, ver_status, visit_id),
        )


def save_visit_outcomes(visit_id: str, outcomes: Dict[str, Any], db_path: Path | str | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO visit_outcomes (
                visit_id, issue_category, issue_description, agreed_action,
                order_received, order_amount, payment_collected, payment_amount,
                payment_method, outstanding_amount, followup_required,
                followup_date, followup_action, responsible_person
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(visit_id) DO UPDATE SET
                issue_category = excluded.issue_category,
                issue_description = excluded.issue_description,
                agreed_action = excluded.agreed_action,
                order_received = excluded.order_received,
                order_amount = excluded.order_amount,
                payment_collected = excluded.payment_collected,
                payment_amount = excluded.payment_amount,
                payment_method = excluded.payment_method,
                outstanding_amount = excluded.outstanding_amount,
                followup_required = excluded.followup_required,
                followup_date = excluded.followup_date,
                followup_action = excluded.followup_action,
                responsible_person = excluded.responsible_person
            """,
            (
                visit_id,
                outcomes.get("issue_category"),
                outcomes.get("issue_description"),
                outcomes.get("agreed_action"),
                1 if outcomes.get("order_received") else 0,
                float(outcomes.get("order_amount") or 0.0),
                1 if outcomes.get("payment_collected") else 0,
                float(outcomes.get("payment_amount") or 0.0),
                outcomes.get("payment_method"),
                outcomes.get("outstanding_amount"),
                1 if outcomes.get("followup_required") else 0,
                outcomes.get("followup_date"),
                outcomes.get("followup_action"),
                outcomes.get("responsible_person"),
            ),
        )


def complete_visit(visit_id: str, db_path: Path | str | None = None) -> Dict[str, Any]:
    with db_session(db_path) as conn:
        v = conn.execute("SELECT * FROM visits WHERE visit_id = ?", (visit_id,)).fetchone()
        if not v:
            raise ValueError(f"Visit {visit_id} not found.")
        if v["visit_status"] == "COMPLETED":
            raise ValueError(f"Visit {visit_id} is already completed.")

        checklist = conn.execute(
            "SELECT answer, is_required FROM visit_checklist WHERE visit_id = ?",
            (visit_id,),
        ).fetchall()
        missing_req = [c for c in checklist if c["is_required"] and not c["answer"]]
        if missing_req:
            raise ValueError("All required checklist questions must be completed before finishing the visit.")

        end_ts = now_iso()
        start_dt = datetime.strptime(v["start_time"], "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(end_ts, "%Y-%m-%d %H:%M:%S")
        dur_secs = max(0, int((end_dt - start_dt).total_seconds()))

        conn.execute(
            """
            UPDATE visits
            SET end_time = ?, duration_seconds = ?, visit_status = 'COMPLETED'
            WHERE visit_id = ?
            """,
            (end_ts, dur_secs, visit_id),
        )

        conn.execute(
            """
            UPDATE visit_plans
            SET status = 'COMPLETED'
            WHERE bdm_id = ? AND outlet_id = ? AND visit_date = ? AND status = 'PLANNED'
            """,
            (v["bdm_id"], v["outlet_id"], v["visit_date"]),
        )

    return {"visit_id": visit_id, "end_time": end_ts, "duration_seconds": dur_secs}


def get_app_visits(
    bdm_id: Optional[str] = None,
    outlet_id: Optional[str] = None,
    db_path: Path | str | None = None,
) -> List[Dict[str, Any]]:
    query = """
        SELECT v.*, o.outlet_name, o.territory, o.outlet_type, b.bdm_name,
               vo.issue_category, vo.issue_description, vo.agreed_action,
               vo.order_received, vo.order_amount, vo.payment_collected, vo.payment_amount,
               vo.payment_method, vo.followup_required, vo.followup_date, vo.followup_action,
               (SELECT COUNT(*) FROM visit_checklist vc WHERE vc.visit_id = v.visit_id AND vc.answer = 1) AS checklist_done,
               (SELECT COUNT(*) FROM visit_checklist vc WHERE vc.visit_id = v.visit_id) AS checklist_total
        FROM visits v
        JOIN outlets o ON v.outlet_id = o.outlet_id
        JOIN bdms b ON v.bdm_id = b.bdm_id
        LEFT JOIN visit_outcomes vo ON v.visit_id = vo.visit_id
        WHERE 1=1
    """
    params: List[Any] = []
    if bdm_id:
        query += " AND v.bdm_id = ?"
        params.append(bdm_id)
    if outlet_id:
        query += " AND v.outlet_id = ?"
        params.append(outlet_id)
    query += " ORDER BY v.start_time DESC"

    with db_session(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def get_imported_visits(
    bdm_id: Optional[str] = None,
    outlet_id: Optional[str] = None,
    limit: int = 500,
    db_path: Path | str | None = None,
) -> List[Dict[str, Any]]:
    query = """
        SELECT iv.*, o.territory, o.outlet_type
        FROM imported_visits iv
        LEFT JOIN outlets o ON iv.outlet_id = o.outlet_id
        WHERE 1=1
    """
    params: List[Any] = []
    if bdm_id:
        query += " AND iv.bdm_id = ?"
        params.append(bdm_id)
    if outlet_id:
        query += " AND iv.outlet_id = ?"
        params.append(outlet_id)
    query += " ORDER BY iv.visit_date DESC, iv.visit_id DESC LIMIT ?"
    params.append(limit)

    with db_session(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]
