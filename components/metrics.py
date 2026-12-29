import streamlit as st


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #f8fafc;
            color: #0f172a;
        }
        .kpi-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 14px 16px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
            margin-bottom: 8px;
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }
        .kpi-value {
            font-size: 1.5rem;
            font-weight: 700;
            color: #0f172a;
            margin-top: 2px;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #475569;
            margin-top: 2px;
        }
        .badge {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
        }
        .badge-active { background: #dcfce7; color: #166534; }
        .badge-declining { background: #ffedd5; color: #9a3412; }
        .badge-inactive { background: #fee2e2; color: #991b1b; }
        .badge-new { background: #e0f2fe; color: #075985; }
        .badge-high { background: #fee2e2; color: #991b1b; }
        .badge-medium { background: #fef3c7; color: #92400e; }
        .badge-low { background: #e2e8f0; color: #334155; }
        .outlet-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 10px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, sub: str = "") -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge(classification: str) -> str:
    cls_map = {
        "ACTIVE": "badge-active",
        "DECLINING": "badge-declining",
        "INACTIVE": "badge-inactive",
        "NEW / UNESTABLISHED": "badge-new",
    }
    css = cls_map.get(classification, "badge-new")
    return f'<span class="badge {css}">{classification}</span>'


def priority_badge(tier: str, score: float) -> str:
    cls_map = {
        "HIGH": "badge-high",
        "MEDIUM": "badge-medium",
        "LOW": "badge-low",
    }
    css = cls_map.get(tier, "badge-low")
    return f'<span class="badge {css}">{tier} ({score:.0f})</span>'
