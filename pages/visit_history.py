from __future__ import annotations

import pandas as pd
import streamlit as st

from services.visit_service import get_app_visits, get_imported_visits
from utils.helpers import format_inr


def render(bdm: dict, outlets_df: pd.DataFrame) -> None:
    st.title("Visit History")

    scope = st.radio("Scope", ["My Visits", "All BDMs (Manager View)"], horizontal=True)
    bdm_filter = bdm["bdm_id"] if scope == "My Visits" else None

    tab_app, tab_imp = st.tabs(["App-Recorded Visits", "Imported Historical Visit Logs"])

    with tab_app:
        app_visits = get_app_visits(bdm_id=bdm_filter)
        if not app_visits:
            st.info("No app-recorded visits found yet.")
        else:
            df_app = pd.DataFrame(app_visits)
            status_f = st.selectbox("Visit Status", ["All", "COMPLETED", "IN_PROGRESS"])
            if status_f != "All":
                df_app = df_app[df_app["visit_status"] == status_f]

            disp_cols = [
                "visit_id", "outlet_name", "territory", "visit_date",
                "visit_status", "verification_status", "order_amount", "payment_amount", "followup_date",
            ]
            st.dataframe(df_app[disp_cols], use_container_width=True, hide_index=True)

            sel_vid = st.selectbox("Inspect Visit Details", df_app["visit_id"].tolist())
            v = df_app[df_app["visit_id"] == sel_vid].iloc[0]
            with st.expander("Visit Inspection", expanded=True):
                st.markdown(
                    f"**Outlet:** {v['outlet_name']} (`{v['outlet_id']}`) | **BDM:** {v['bdm_name']}  \n"
                    f"**Start:** {v['start_time']} | **End:** {v['end_time'] or 'In Progress'} | **Duration:** {v['duration_seconds'] or 0}s  \n"
                    f"**Verification:** `{v['verification_status']}` | **Checklist:** {v['checklist_done']}/{v['checklist_total']}  \n"
                    f"**Issue:** {v['issue_category'] or 'N/A'} — {v['issue_description'] or 'No notes'}  \n"
                    f"**Order:** {format_inr(v['order_amount'])} | **Payment:** {format_inr(v['payment_amount'])} | **Follow-up:** {v['followup_date'] or 'None'}"
                )

    with tab_imp:
        st.caption("Historical records imported from `visit-log.csv` (read-only, preserved separately from app visits).")
        imp_visits = get_imported_visits(bdm_id=bdm_filter, limit=300)
        if not imp_visits:
            st.info("No imported historical visits found.")
        else:
            df_imp = pd.DataFrame(imp_visits)[
                ["visit_id", "visit_date", "bdm_name", "outlet_id", "outlet_name", "territory", "check_in", "duration_mins", "purpose", "remarks"]
            ]
            st.dataframe(df_imp, use_container_width=True, hide_index=True)
