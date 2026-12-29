from __future__ import annotations

import pandas as pd
import streamlit as st

from services.visit_service import add_to_visit_plan, get_visit_plans, remove_from_visit_plan
from utils.helpers import today_iso
from utils.validators import validate_coordinates


def render(bdm: dict, outlets_df: pd.DataFrame, metrics_map: dict, priority_map: dict) -> None:
    st.title("Visit Planner")
    st.caption(f"Daily Visit Plan for **{bdm['bdm_name']}** ({today_iso()})")

    my_outlets = outlets_df[outlets_df["bdm_id"] == bdm["bdm_id"]].copy()
    plans = get_visit_plans(bdm["bdm_id"], today_iso())
    planned_ids = {p["outlet_id"] for p in plans}

    col_plan, col_add = st.columns([1.2, 1])

    with col_plan:
        st.subheader(f"Today's Planned Visits ({len(plans)})")
        if not plans:
            st.info("No outlets planned for today. Add outlets from the right panel.")
        else:
            for p in plans:
                oid = p["outlet_id"]
                status_icon = "✅" if p["status"] == "COMPLETED" else "🕒"
                st.markdown(f"{status_icon} **{p['outlet_name']}** (`{oid}`) — `{p['status']}`")
                b1, b2 = st.columns(2)
                with b1:
                    if p["status"] == "PLANNED" and st.button("Start Visit", key=f"plan_start_{oid}", type="primary", use_container_width=True):
                        st.session_state["selected_outlet_id"] = oid
                        st.session_state["nav_page"] = "Start a Visit"
                        st.rerun()
                with b2:
                    if p["status"] == "PLANNED" and st.button("Remove", key=f"plan_rem_{p['plan_id']}", use_container_width=True):
                        remove_from_visit_plan(p["plan_id"])
                        st.rerun()

    with col_add:
        st.subheader("Add Outlets to Today's Plan")
        available = my_outlets[~my_outlets["outlet_id"].isin(planned_ids)].copy()
        if available.empty:
            st.success("All assigned outlets are already in today's plan.")
        else:
            available["score"] = available["outlet_id"].map(lambda x: priority_map[x].score)
            available = available.sort_values("score", ascending=False)
            options = {
                f"{r['outlet_name']} ({r['outlet_id']}) — Priority {r['score']:.0f}": r["outlet_id"]
                for _, r in available.iterrows()
            }
            sel_label = st.selectbox("Select Outlet", list(options.keys()))
            if st.button("Add to Today's Plan", type="primary", use_container_width=True):
                add_to_visit_plan(bdm["bdm_id"], options[sel_label], today_iso())
                st.rerun()

    st.divider()
    st.subheader("Outlet Locations")
    coords_df = my_outlets[
        my_outlets.apply(lambda r: validate_coordinates(r["latitude"], r["longitude"]), axis=1)
    ][["outlet_name", "latitude", "longitude"]].rename(columns={"latitude": "lat", "longitude": "lon"})

    if coords_df.empty:
        st.info("Location coordinates are unavailable for your assigned outlets.")
    else:
        st.map(coords_df)
