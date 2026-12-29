from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def billing_trend_chart(df_billing: pd.DataFrame, title: str = "6-Month Billing Trend"):
    if df_billing.empty:
        fig = go.Figure()
        fig.update_layout(title="No billing data available", height=280)
        return fig

    fig = px.bar(
        df_billing,
        x="billing_month",
        y="billing_amount",
        text_auto=".2s",
        title=title,
        labels={"billing_month": "Month", "billing_amount": "Billing (₹)"},
        color_discrete_sequence=["#2563eb"],
    )
    fig.update_layout(
        height=300,
        margin=dict(l=16, r=16, t=42, b=24),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        xaxis=dict(type="category"),
        yaxis=dict(gridcolor="#f1f5f9"),
    )
    return fig


def classification_pie_chart(counts: dict[str, int], title: str = "Outlet Classification"):
    if not counts or sum(counts.values()) == 0:
        return go.Figure()
    df = pd.DataFrame({"Status": list(counts.keys()), "Count": list(counts.values())})
    color_map = {
        "ACTIVE": "#16a34a",
        "DECLINING": "#ea580c",
        "INACTIVE": "#dc2626",
        "NEW / UNESTABLISHED": "#0284c7",
    }
    fig = px.pie(
        df,
        names="Status",
        values="Count",
        title=title,
        color="Status",
        color_discrete_map=color_map,
        hole=0.45,
    )
    fig.update_layout(height=300, margin=dict(l=12, r=12, t=42, b=12))
    return fig
