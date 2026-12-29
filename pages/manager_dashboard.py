from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components.charts import billing_trend_chart, classification_pie_chart
from components.metrics import kpi_card
from database.db import db_session
from services.visit_service import get_app_visits


def render(outlets_df: pd.DataFrame, metrics_map: dict) -> None:
    st.title("Manager Overview")
    st.caption("Secondary management visibility — territory coverage, BDM activity, and data quality.")

    total_outlets = len(outlets_df)
    cls_counts = {"ACTIVE": 0, "DECLINING": 0, "INACTIVE": 0, "NEW / UNESTABLISHED": 0}
    for oid in outlets_df["outlet_id"]:
        c = metrics_map[oid].classification
        cls_counts[c] = cls_counts.get(c, 0) + 1

    app_visits = get_app_visits()
    completed_v = sum(1 for v in app_visits if v["visit_status"] == "COMPLETED")
    in_prog_v = sum(1 for v in app_visits if v["visit_status"] == "IN_PROGRESS")
    gps_v = sum(1 for v in app_visits if v["location_status"] == "CAPTURED")
    fu_pending = sum(1 for v in app_visits if v.get("followup_required"))

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Total Outlets", str(total_outlets), f"{cls_counts['ACTIVE']} active")
    with c2:
        kpi_card("Declining / Inactive", f"{cls_counts['DECLINING']} / {cls_counts['INACTIVE']}", "Needs BDM focus")
    with c3:
        kpi_card("App Visits", str(len(app_visits)), f"{completed_v} completed • {in_prog_v} in progress")
    with c4:
        kpi_card("GPS Captured / Follow-ups", f"{gps_v} / {fu_pending}", "Evidence & pending actions")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(classification_pie_chart(cls_counts), use_container_width=True)
    with col2:
        with db_session() as conn:
            df_m = pd.read_sql_query(
                "SELECT billing_month, SUM(billing_amount) AS billing_amount FROM billing GROUP BY billing_month ORDER BY billing_month ASC",
                conn,
            )
        st.plotly_chart(billing_trend_chart(df_m, "Overall Monthly Billing Trend"), use_container_width=True)

    st.subheader("Territory-Wise Outlet Coverage")
    terr_df = outlets_df.copy()
    terr_df["classification"] = terr_df["outlet_id"].map(lambda x: metrics_map[x].classification)
    terr_summary = terr_df.groupby(["territory", "classification"]).size().reset_index(name="count")
    fig_terr = px.bar(
        terr_summary,
        x="territory",
        y="count",
        color="classification",
        title="Outlets by Territory & Classification",
        barmode="stack",
        color_discrete_map={
            "ACTIVE": "#16a34a",
            "DECLINING": "#ea580c",
            "INACTIVE": "#dc2626",
            "NEW / UNESTABLISHED": "#0284c7",
        },
    )
    fig_terr.update_layout(height=340, margin=dict(l=12, r=12, t=42, b=24))
    st.plotly_chart(fig_terr, use_container_width=True)

    with db_session() as conn:
        warn_cnt = conn.execute("SELECT COUNT(*) FROM import_warnings").fetchone()[0]
    if warn_cnt > 0:
        with st.expander(f"Data Quality Warnings ({warn_cnt} logged during CSV import)"):
            with db_session() as conn:
                df_w = pd.read_sql_query(
                    "SELECT source_file, row_ref, warning_message FROM import_warnings ORDER BY id DESC LIMIT 100",
                    conn,
                )
            st.dataframe(df_w, use_container_width=True, hide_index=True)
