from __future__ import annotations

from datetime import date
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from components.checklist import render_checklist
from components.metrics import priority_badge, status_badge
from services.location_service import evaluate_verification_status
from services.visit_service import (
    complete_visit,
    get_app_visits,
    get_in_progress_visit,
    get_visit_checklist,
    save_checklist_responses,
    save_visit_outcomes,
    start_visit,
    update_visit_verification,
)
from utils.helpers import format_inr
from utils.validators import validate_followup_date, validate_non_negative_amount


def _browser_geolocation_widget() -> None:
    """Lightweight HTML/JS widget to request browser GPS and display coordinates to the BDM."""
    components.html(
        """
        <div style="font-family:sans-serif; padding:8px 12px; background:#f1f5f9; border-radius:8px; border:1px solid #cbd5e1;">
            <button onclick="getLoc()" style="background:#2563eb; color:white; border:none; padding:6px 12px; border-radius:6px; cursor:pointer; font-weight:600;">
                Capture Browser GPS
            </button>
            <span id="loc_out" style="margin-left:10px; font-size:0.85rem; color:#334155;">Click to request browser location permission</span>
        </div>
        <script>
        function getLoc() {
            const out = document.getElementById('loc_out');
            if (!navigator.geolocation) {
                out.innerText = 'Geolocation not supported by this browser.';
                return;
            }
            out.innerText = 'Requesting location...';
            navigator.geolocation.getCurrentPosition(
                (pos) => {
                    const lat = pos.coords.latitude.toFixed(6);
                    const lon = pos.coords.longitude.toFixed(6);
                    const acc = Math.round(pos.coords.accuracy);
                    out.innerText = `Captured: ${lat}, ${lon} (±${acc}m) — enter below if needed`;
                },
                (err) => {
                    out.innerText = 'Location permission denied or unavailable. You may continue with manual fallback.';
                },
                { enableHighAccuracy: true, timeout: 8000 }
            );
        }
        </script>
        """,
        height=60,
    )


def render(bdm: dict, outlets_df: pd.DataFrame, metrics_map: dict, priority_map: dict) -> None:
    st.title("Start a Visit")

    in_prog = get_in_progress_visit(bdm["bdm_id"])

    # STEP 1 & STEP 2: Select Outlet & Start Visit (if no visit is currently IN_PROGRESS)
    if not in_prog:
        my_outlets = outlets_df[outlets_df["bdm_id"] == bdm["bdm_id"]].copy()
        if my_outlets.empty:
            st.warning("No outlets assigned to this BDM.")
            return

        outlet_options = {
            f"{r['outlet_name']} ({r['outlet_id']})": r["outlet_id"]
            for _, r in my_outlets.iterrows()
        }
        default_oid = st.session_state.get("selected_outlet_id")
        default_idx = 0
        if default_oid and default_oid in outlet_options.values():
            default_idx = list(outlet_options.values()).index(default_oid)

        sel_label = st.selectbox("Step 1: Select Outlet", list(outlet_options.keys()), index=default_idx)
        oid = outlet_options[sel_label]
        row = my_outlets[my_outlets["outlet_id"] == oid].iloc[0]
        met = metrics_map[oid]
        prio = priority_map[oid]

        st.markdown(
            f"""
            <div class="outlet-card">
                <strong>{row['outlet_name']}</strong> <code>{oid}</code> • {row['territory']} • {row['outlet_type']}<br/>
                {status_badge(met.classification)} {priority_badge(prio.tier, prio.score)}<br/>
                <span style="font-size:0.85rem; color:#475569;">
                    Latest Billing: <strong>{format_inr(met.latest_billing) if met.latest_billing is not None else 'No record'}</strong> |
                    Priority Reason: {prio.reasons[0]}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader("Step 2: Location Evidence & Start Visit")
        _browser_geolocation_widget()
        with st.expander("Optional: Enter Captured GPS Coordinates or Outlet QR Code"):
            g1, g2, g3 = st.columns(3)
            with g1:
                lat_in = st.number_input("Latitude", value=0.0, format="%.6f")
            with g2:
                lon_in = st.number_input("Longitude", value=0.0, format="%.6f")
            with g3:
                acc_in = st.number_input("Accuracy (m)", value=0.0, min_value=0.0)
            qr_in = st.text_input("Outlet QR Code Confirmation (enter Outlet ID, e.g. OA0001)", placeholder=oid)

        if st.button("Start Visit", type="primary", use_container_width=True):
            lat_val = lat_in if lat_in != 0.0 else None
            lon_val = lon_in if lon_in != 0.0 else None
            acc_val = acc_in if acc_in > 0 else None
            qr_ok = qr_in.strip().upper() == oid.upper()
            vid = start_visit(bdm["bdm_id"], oid, lat_val, lon_val, acc_val, qr_ok)
            st.session_state["active_visit_id"] = vid
            st.success(f"Visit {vid} started!")
            st.rerun()
        return

    # Active IN_PROGRESS Visit Workflow (Steps 3 to 7)
    vid = in_prog["visit_id"]
    oid = in_prog["outlet_id"]
    st.info(
        f"**Active Visit:** `{vid}` • **{in_prog['outlet_name']}** (`{oid}`, {in_prog['outlet_type']}) • Started: {in_prog['start_time']}"
    )

    _, ver_label = evaluate_verification_status(
        in_prog["location_status"], bool(in_prog["qr_confirmed"]), in_prog["distance_meters"]
    )
    st.caption(f"Verification Status: **{ver_label}** (Note: GPS/QR provides location evidence, not proof of conversation quality.)")

    if not in_prog["qr_confirmed"]:
        qr_col1, qr_col2 = st.columns([2, 1])
        with qr_col1:
            qr_code = st.text_input("Confirm Outlet QR Code (type Outlet ID)", key=f"qr_{vid}", placeholder=oid)
        with qr_col2:
            st.write("")
            st.write("")
            if st.button("Verify QR", key=f"qr_btn_{vid}"):
                if qr_code.strip().upper() == oid.upper():
                    update_visit_verification(vid, qr_confirmed=True)
                    st.success("Outlet QR confirmed!")
                    st.rerun()
                else:
                    st.error("QR code does not match this outlet.")

    # STEP 3: Outlet-specific checklist
    st.subheader("Step 3: Outlet-Specific Checklist (Max 5 Questions)")
    checklist_items = get_visit_checklist(vid)
    updated_chk = render_checklist(vid, checklist_items)
    if st.button("Save Checklist Progress", key=f"save_chk_{vid}"):
        save_checklist_responses(vid, updated_chk)
        st.success("Checklist progress saved.")

    st.divider()

    # STEP 4, 5, 6: Discussion, Order & Payment, Follow-up
    with st.form(key=f"visit_outcome_form_{vid}"):
        st.subheader("Step 4: Discussion & Issue Recording")
        issue_cat = st.selectbox(
            "Main Business Challenge",
            [
                "No major issue",
                "Declining sales / low footfall",
                "Product availability / stockout",
                "Pricing or scheme-related issue",
                "Competitor-related issue",
                "Payment / credit issue",
                "Other issue",
            ],
        )
        issue_desc = st.text_area("Brief Discussion Notes (optional)", placeholder="Key points discussed with the shop owner...")
        agreed_action = st.text_input("Agreed Action", placeholder="e.g., Share Diwali scheme brochure & follow up on Friday")

        st.subheader("Step 5: Order & Payment Information")
        o1, o2 = st.columns(2)
        with o1:
            order_rec = st.checkbox("Order Received?")
            order_amt = st.number_input("Order Amount (₹)", min_value=0.0, step=1000.0)
        with o2:
            pay_rec = st.checkbox("Payment Collected?")
            pay_amt = st.number_input("Payment Amount (₹)", min_value=0.0, step=1000.0)
        pay_method = st.selectbox("Payment Method (if collected)", ["N/A", "NEFT/RTGS", "UPI", "Cheque", "Cash"])

        st.subheader("Step 6: Follow-Up Scheduling")
        f1, f2 = st.columns(2)
        with f1:
            fu_req = st.checkbox("Follow-up Required?")
            fu_date = st.date_input("Next Follow-up Date", value=date.today())
        with f2:
            fu_action = st.text_input("Follow-up Action", placeholder="e.g., Collect pending payment")
            resp_person = st.text_input("Responsible Person", value=bdm["bdm_name"])

        st.subheader("Step 7: Complete Visit")
        submitted = st.form_submit_button("Complete Visit", type="primary", use_container_width=True)

        if submitted:
            save_checklist_responses(vid, updated_chk)
            ok1, msg1 = validate_non_negative_amount(order_amt, "Order Amount")
            ok2, msg2 = validate_non_negative_amount(pay_amt, "Payment Amount")
            v_date = date.fromisoformat(in_prog["visit_date"])
            ok3, msg3 = validate_followup_date(fu_req, fu_date, v_date)

            if not (ok1 and ok2 and ok3):
                for m in (msg1, msg2, msg3):
                    if m:
                        st.error(m)
            else:
                save_visit_outcomes(
                    vid,
                    {
                        "issue_category": issue_cat,
                        "issue_description": issue_desc,
                        "agreed_action": agreed_action,
                        "order_received": order_rec,
                        "order_amount": order_amt,
                        "payment_collected": pay_rec,
                        "payment_amount": pay_amt,
                        "payment_method": pay_method if pay_rec else "N/A",
                        "followup_required": fu_req,
                        "followup_date": fu_date.isoformat() if fu_req else None,
                        "followup_action": fu_action,
                        "responsible_person": resp_person,
                    },
                )
                try:
                    res = complete_visit(vid)
                    st.session_state.pop("active_visit_id", None)
                    st.success(f"Visit `{vid}` completed in {res['duration_seconds']}s and saved to database!")
                    st.balloons()
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
