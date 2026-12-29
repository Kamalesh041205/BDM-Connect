from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import billing_trend_chart
from components.metrics import kpi_card, priority_badge, status_badge
from database.db import db_session
from services.visit_service import get_app_visits, get_in_progress_visit, get_visit_plans
from utils.helpers import format_inr, today_iso


def render(bdm: dict, outlets_df: pd.DataFrame, metrics_map: dict, priority_map: dict) -> None:
    st.title(f"Welcome, {bdm['bdm_name']}")
    st.caption(f"BDM ID: `{bdm['bdm_id']}` • Territory: **{bdm['territory']}** • Demo Mode")

    in_prog = get_in_progress_visit(bdm["bdm_id"])
    if in_prog:
        st.warning(
            f"You have an **IN_PROGRESS** visit at **{in_prog['outlet_name']}** (`{in_prog['outlet_id']}`) started at {in_prog['start_time']}."
        )
        if st.button("Resume In-Progress Visit", type="primary"):
            st.session_state["active_visit_id"] = in_prog["visit_id"]
            st.session_state["nav_page"] = "Start a Visit"
            st.rerun()

    my_outlets = outlets_df[outlets_df["bdm_id"] == bdm["bdm_id"]].copy()
    total_outlets = len(my_outlets)
    active_cnt = sum(1 for oid in my_outlets["outlet_id"] if metrics_map[oid].classification == "ACTIVE")
    declining_cnt = sum(1 for oid in my_outlets["outlet_id"] if metrics_map[oid].classification == "DECLINING")
    inactive_cnt = sum(1 for oid in my_outlets["outlet_id"] if metrics_map[oid].classification == "INACTIVE")

    plans = get_visit_plans(bdm["bdm_id"], today_iso())
    planned_cnt = len(plans)
    completed_today = sum(1 for p in plans if p["status"] == "COMPLETED")
    remaining_today = planned_cnt - completed_today

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Assigned Outlets", str(total_outlets), f"Territory: {bdm['territory']}")
    with c2:
        kpi_card("Active Billing", str(active_cnt), f"{declining_cnt} declining")
    with c3:
        kpi_card("Inactive Outlets", str(inactive_cnt), "Need reactivation")
    with c4:
        kpi_card("Today's Plan", f"{completed_today}/{planned_cnt}", f"{remaining_today} remaining")

    st.subheader("What Should I Do Today? — Outlets Needing Attention")
    if my_outlets.empty:
        st.info("No outlets assigned to this BDM.")
    else:
        my_outlets["priority_score"] = my_outlets["outlet_id"].map(lambda x: priority_map[x].score)
        my_outlets["priority_tier"] = my_outlets["outlet_id"].map(lambda x: priority_map[x].tier)
        my_outlets["classification"] = my_outlets["outlet_id"].map(lambda x: metrics_map[x].classification)
        my_outlets["latest_billing"] = my_outlets["outlet_id"].map(lambda x: metrics_map[x].latest_billing)

        attention = my_outlets.sort_values("priority_score", ascending=False).head(6)
        for _, row in attention.iterrows():
            oid = row["outlet_id"]
            prio = priority_map[oid]
            met = metrics_map[oid]
            reasons_html = " • ".join(prio.reasons[:2])
            latest_str = format_inr(met.latest_billing) if met.latest_billing is not None else "No record"
            st.markdown(
                f"""
                <div class="outlet-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;">
                        <div><strong>{row['outlet_name']}</strong> <code>{oid}</code> ({row['outlet_type']})</div>
                        <div>{status_badge(met.classification)} {priority_badge(prio.tier, prio.score)}</div>
                    </div>
                    <div style="font-size:0.85rem; color:#475569; margin-top:6px;">
                        Latest Billing: <strong>{latest_str}</strong> | Last Visit: <strong>{prio.last_visit_date or 'Never'}</strong><br/>
                        <em>Why prioritized:</em> {reasons_html}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            bcol1, bcol2 = st.columns([1, 1])
            with bcol1:
                if st.button("View Details", key=f"dash_det_{oid}", use_container_width=True):
                    st.session_state["selected_outlet_id"] = oid
                    st.session_state["nav_page"] = "Outlet Detail"
                    st.rerun()
            with bcol2:
                if st.button("Start Visit", key=f"dash_vis_{oid}", type="primary", use_container_width=True):
                    st.session_state["selected_outlet_id"] = oid
                    st.session_state["nav_page"] = "Start a Visit"
                    st.rerun()

    col_chart, col_act = st.columns([1.2, 1])
    with col_chart:
        st.subheader("Territory Monthly Billing")
        with db_session() as conn:
            df_t = pd.read_sql_query(
                """
                SELECT b.billing_month, SUM(b.billing_amount) AS billing_amount
                FROM billing b
                JOIN outlets o ON b.outlet_id = o.outlet_id
                WHERE o.bdm_id = ?
                GROUP BY b.billing_month
                ORDER BY b.billing_month ASC
                """,
                conn,
                params=(bdm["bdm_id"],),
            )
        st.plotly_chart(billing_trend_chart(df_t, f"{bdm['territory']} Billing Trend"), use_container_width=True)

    with col_act:
        st.subheader("Recent App Visits")
        recent = get_app_visits(bdm_id=bdm["bdm_id"])[:5]
        if not recent:
            st.info("No app visits recorded yet. Use 'Start a Visit' to log your first field visit.")
        else:
            for v in recent:
                st.markdown(
                    f"- **{v['outlet_name']}** (`{v['visit_date']}`) — {v['visit_status']} | Order: {format_inr(v.get('order_amount'))}"
                )
