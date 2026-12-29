from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import billing_trend_chart
from components.metrics import kpi_card, priority_badge, status_badge
from database.db import db_session
from services.visit_service import get_app_visits, get_imported_visits
from utils.helpers import format_inr


def render(bdm: dict, outlets_df: pd.DataFrame, metrics_map: dict, priority_map: dict) -> None:
    outlet_id = st.session_state.get("selected_outlet_id")
    if not outlet_id or outlet_id not in metrics_map:
        my_outlets = outlets_df[outlets_df["bdm_id"] == bdm["bdm_id"]]
        if my_outlets.empty:
            st.warning("No outlets available.")
            return
        outlet_id = my_outlets.iloc[0]["outlet_id"]
        st.session_state["selected_outlet_id"] = outlet_id

    row = outlets_df[outlets_df["outlet_id"] == outlet_id].iloc[0]
    met = metrics_map[outlet_id]
    prio = priority_map[outlet_id]

    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.title(f"{row['outlet_name']}")
        st.markdown(
            f"`{outlet_id}` • **{row['outlet_type']}** • {row['territory']} • "
            f"{status_badge(met.classification)} {priority_badge(prio.tier, prio.score)}",
            unsafe_allow_html=True,
        )
    with top_r:
        if st.button("START VISIT", type="primary", use_container_width=True):
            st.session_state["selected_outlet_id"] = outlet_id
            st.session_state["nav_page"] = "Start a Visit"
            st.rerun()

    st.divider()

    # A. Outlet Information
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Owner", str(row["owner_name"] or "N/A"), f"Phone: {row['phone'] or 'N/A'}")
    with c2:
        kpi_card("Credit Terms", str(row["credit_days"] or "N/A"), f"Onboarded: {row['onboarded_date'] or 'N/A'}")
    with c3:
        kpi_card("6-Month Total", format_inr(met.total_billing), f"{met.total_units} units | {met.positive_months} active mos")
    with c4:
        mom_str = f"{met.mom_pct_change:+.1f}%" if met.mom_pct_change is not None else "N/A"
        kpi_card("Latest Billing", format_inr(met.latest_billing) if met.latest_billing is not None else "No record", f"MoM: {mom_str}")

    # B. Billing Performance
    st.subheader("6-Month Billing Performance")
    with db_session() as conn:
        df_bill = pd.read_sql_query(
            "SELECT billing_month, units, billing_amount FROM billing WHERE outlet_id = ? ORDER BY billing_month ASC",
            conn,
            params=(outlet_id,),
        )
    st.plotly_chart(billing_trend_chart(df_bill, f"Monthly Billing — {row['outlet_name']}"), use_container_width=True)

    # C. Business Insights
    st.subheader("Business Insights & Priority Rationale")
    for ins in met.insights:
        st.info(ins)
    for rsn in prio.reasons:
        st.caption(f"• Priority factor: {rsn}")

    # D. Previous Visits
    st.subheader("Previous Visits")
    app_v = get_app_visits(outlet_id=outlet_id)
    imp_v = get_imported_visits(outlet_id=outlet_id, limit=25)

    if app_v:
        st.markdown("**Recent App Visits**")
        for v in app_v:
            st.markdown(
                f"- **{v['visit_date']}** ({v['bdm_name']}) — `{v['visit_status']}` | "
                f"Checklist: {v['checklist_done']}/{v['checklist_total']} | "
                f"Order: {format_inr(v.get('order_amount'))} | Payment: {format_inr(v.get('payment_amount'))} | "
                f"Follow-up: {v.get('followup_date') or 'None'}"
            )

    if imp_v:
        st.markdown("**Historical Imported Visit Logs**")
        df_imp = pd.DataFrame(imp_v)[["visit_id", "visit_date", "bdm_name", "check_in", "duration_mins", "purpose", "remarks"]]
        st.dataframe(df_imp, use_container_width=True, hide_index=True)
    elif not app_v:
        st.info("No previous visit records found for this outlet.")
