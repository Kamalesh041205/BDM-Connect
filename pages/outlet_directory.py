from __future__ import annotations

import pandas as pd
import streamlit as st

from components.metrics import priority_badge, status_badge
from utils.helpers import format_inr


def render(bdm: dict, outlets_df: pd.DataFrame, metrics_map: dict, priority_map: dict) -> None:
    st.title("Outlet Directory")

    scope = st.radio(
        "View Scope",
        ["My Assigned Outlets", "All Outlets (Manager View)"],
        horizontal=True,
    )
    df = outlets_df[outlets_df["bdm_id"] == bdm["bdm_id"]].copy() if scope == "My Assigned Outlets" else outlets_df.copy()

    df["latest_billing"] = df["outlet_id"].map(lambda x: metrics_map[x].latest_billing if metrics_map[x].latest_billing is not None else -1.0)
    df["classification"] = df["outlet_id"].map(lambda x: metrics_map[x].classification)
    df["priority_score"] = df["outlet_id"].map(lambda x: priority_map[x].score)
    df["priority_tier"] = df["outlet_id"].map(lambda x: priority_map[x].tier)
    df["last_visit"] = df["outlet_id"].map(lambda x: priority_map[x].last_visit_date or "")

    f1, f2, f3 = st.columns(3)
    with f1:
        search = st.text_input("Search by Outlet Name or ID", placeholder="e.g. Bharath or OA0001")
    with f2:
        types = ["All"] + sorted(df["outlet_type"].dropna().unique().tolist())
        sel_type = st.selectbox("Outlet Type", types)
    with f3:
        statuses = ["All", "ACTIVE", "DECLINING", "INACTIVE", "NEW / UNESTABLISHED"]
        sel_status = st.selectbox("Billing Status", statuses)

    f4, f5, f6 = st.columns(3)
    with f4:
        territories = ["All"] + sorted(df["territory"].dropna().unique().tolist())
        sel_terr = st.selectbox("Territory", territories)
    with f5:
        tiers = ["All", "HIGH", "MEDIUM", "LOW"]
        sel_tier = st.selectbox("Priority Tier", tiers)
    with f6:
        sort_by = st.selectbox("Sort By", ["Priority (High to Low)", "Latest Billing (High to Low)", "Last Visit (Oldest First)"])

    if search:
        q = search.strip().lower()
        df = df[df["outlet_name"].str.lower().str.contains(q, na=False) | df["outlet_id"].str.lower().str.contains(q, na=False)]
    if sel_type != "All":
        df = df[df["outlet_type"] == sel_type]
    if sel_status != "All":
        df = df[df["classification"] == sel_status]
    if sel_terr != "All":
        df = df[df["territory"] == sel_terr]
    if sel_tier != "All":
        df = df[df["priority_tier"] == sel_tier]

    if sort_by == "Priority (High to Low)":
        df = df.sort_values("priority_score", ascending=False)
    elif sort_by == "Latest Billing (High to Low)":
        df = df.sort_values("latest_billing", ascending=False)
    else:
        df = df.sort_values("last_visit", ascending=True)

    st.caption(f"Showing {len(df)} outlet(s)")

    for _, row in df.head(50).iterrows():
        oid = row["outlet_id"]
        met = metrics_map[oid]
        prio = priority_map[oid]
        latest_str = format_inr(met.latest_billing) if met.latest_billing is not None else "No record"
        st.markdown(
            f"""
            <div class="outlet-card">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;">
                    <div><strong>{row['outlet_name']}</strong> <code>{oid}</code> • {row['territory']} • {row['outlet_type']}</div>
                    <div>{status_badge(met.classification)} {priority_badge(prio.tier, prio.score)}</div>
                </div>
                <div style="font-size:0.84rem; color:#475569; margin-top:4px;">
                    Latest Billing: <strong>{latest_str}</strong> | Last Visit: <strong>{prio.last_visit_date or 'Never'}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Open Profile", key=f"dir_det_{oid}", use_container_width=True):
                st.session_state["selected_outlet_id"] = oid
                st.session_state["nav_page"] = "Outlet Detail"
                st.rerun()
        with c2:
            if st.button("Start Visit", key=f"dir_vis_{oid}", type="primary", use_container_width=True):
                st.session_state["selected_outlet_id"] = oid
                st.session_state["nav_page"] = "Start a Visit"
                st.rerun()
