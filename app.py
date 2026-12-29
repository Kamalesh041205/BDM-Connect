from __future__ import annotations

import pandas as pd
import streamlit as st

from components.metrics import inject_custom_css
from database.db import db_session
from pages import (
    dashboard,
    manager_dashboard,
    outlet_detail,
    outlet_directory,
    start_visit,
    visit_history,
    visit_planner,
)
from services.billing_service import get_all_outlet_billing_metrics
from services.data_import_service import import_all_csvs
from services.priority_service import calculate_priority, get_last_visit_dates

st.set_page_config(
    page_title="BDM Connect — Retail Outlet Visit & BI",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()


@st.cache_resource
def bootstrap_data() -> dict:
    return import_all_csvs()


bootstrap_data()

with db_session() as conn:
    bdms_df = pd.read_sql_query("SELECT * FROM bdms ORDER BY bdm_id ASC", conn)
    outlets_df = pd.read_sql_query("SELECT * FROM outlets ORDER BY outlet_id ASC", conn)

metrics_map = get_all_outlet_billing_metrics()
last_visits_map = get_last_visit_dates()
priority_map = {
    oid: calculate_priority(metrics_map[oid], last_visits_map.get(oid))
    for oid in outlets_df["outlet_id"]
}

with st.sidebar:
    st.markdown("### 📱 BDM Connect")
    st.caption("Apple iPhone Distribution • Tamil Nadu")

    bdm_options = {f"{r['bdm_name']} ({r['territory']})": r.to_dict() for _, r in bdms_df.iterrows()}
    sel_bdm_label = st.selectbox("Demo BDM Profile", list(bdm_options.keys()))
    current_bdm = bdm_options[sel_bdm_label]

    nav_items = [
        "My Dashboard",
        "My Outlets",
        "Outlet Detail",
        "Visit Planner",
        "Start a Visit",
        "Visit History",
        "Manager Overview",
    ]
    default_nav = st.session_state.get("nav_page", "My Dashboard")
    if default_nav not in nav_items:
        default_nav = "My Dashboard"

    selected_page = st.radio(
        "Navigation",
        nav_items,
        index=nav_items.index(default_nav),
        label_visibility="collapsed",
    )
    st.session_state["nav_page"] = selected_page

if selected_page == "My Dashboard":
    dashboard.render(current_bdm, outlets_df, metrics_map, priority_map)
elif selected_page == "My Outlets":
    outlet_directory.render(current_bdm, outlets_df, metrics_map, priority_map)
elif selected_page == "Outlet Detail":
    outlet_detail.render(current_bdm, outlets_df, metrics_map, priority_map)
elif selected_page == "Visit Planner":
    visit_planner.render(current_bdm, outlets_df, metrics_map, priority_map)
elif selected_page == "Start a Visit":
    start_visit.render(current_bdm, outlets_df, metrics_map, priority_map)
elif selected_page == "Visit History":
    visit_history.render(current_bdm, outlets_df)
elif selected_page == "Manager Overview":
    manager_dashboard.render(outlets_df, metrics_map)
