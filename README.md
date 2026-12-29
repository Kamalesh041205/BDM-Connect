# BDM Connect — Retail Outlet Visit Management & Business Intelligence System

## 1. Project Overview
**BDM Connect** is a field-sales CRM and business intelligence web application built for an Apple iPhone distribution business operating across Tamil Nadu, India. It is designed **BDM-first**—helping Business Development Managers (BDMs) prioritize daily outlet visits, review 6-month billing history before walking into a shop, conduct structured outlet-type-specific discussions, capture browser GPS/QR verification evidence, record orders and payments, and schedule follow-ups. Management visibility is provided as a secondary module.

---

## 2. Business Problem
- The distribution business manages retail outlets across 12 Tamil Nadu territories with 12 BDMs.
- Many outlets have stopped billing or are declining.
- Management lacks trustworthy visit logs, cannot distinguish between nearby outlets, and does not know whether BDMs are spending time on high-priority outlets or what happens during outlet conversations.
- BDMs lack a mobile-friendly field tool to plan daily visits and review outlet performance on the go.

---

## 3. Proposed Solution
BDM Connect unifies real CSV data (`bdms.csv`, `outlets.csv`, `billing-monthly.csv`, `visit-log.csv`) into a normalized SQLite database (`database/app.db`) and provides:
1. **BDM Dashboard**: Answers *"What should I do today?"* with assigned outlet KPIs, today's planned/completed visits, prioritized attention list with explanations, territory billing trend, and recent activity.
2. **Outlet Directory & Outlet Detail**: Searchable/filterable directory, 6-month Plotly billing chart, data-backed business insights, historical + app visit logs, and a prominent **Start Visit** action.
3. **Visit Planner**: Daily visit plan builder with add/remove/complete controls.
4. **End-to-End Visit Management Workflow**:
   - **Step 1**: Select outlet (with priority reason & billing status).
   - **Step 2**: Start visit (unique Visit ID, timestamp, browser GPS capture with graceful permission-denial fallback).
   - **Step 3**: Outlet-type-specific 5-question checklist (`General Trade`, `Mobile Specialist`, `Premium Reseller`, `Multi-Yard`, or `Default`).
   - **Step 4**: Structured discussion & issue recording + agreed action.
   - **Step 5**: Optional order received & payment collected recording (validated non-negative; orders are not treated as confirmed billing).
   - **Step 6**: Follow-up scheduling (date validated `>= visit_date`).
   - **Step 7**: Final review & completion (calculates duration, persists to SQLite, prevents duplicate completion).
5. **Transparent Visit Verification**: Distinguishes GPS capture, accuracy, manual selection, and optional outlet QR confirmation without pretending GPS proves a conversation occurred.
6. **Visit History & Manager Overview**: Clearly separates imported historical visit logs from newly created application visits.

---

## 4. Features
- Idempotent CSV import with validation warnings (`import_warnings` table) — never silently discards invalid records.
- 6-month billing analysis (total, latest, previous, average, high/low, MoM change, consecutive zero-billing months, positive months).
- Configurable outlet classification (`ACTIVE`, `DECLINING`, `INACTIVE`, `NEW / UNESTABLISHED`).
- Explainable visit priority scoring with configurable weights and human-readable reasons.
- Mobile-responsive Streamlit UI with custom CSS cards and badges.

---

## 5. Technology Stack
- **Frontend**: Streamlit, Custom CSS, HTML/JS component for browser geolocation
- **Backend**: Python 3.13
- **Database**: SQLite (`PRAGMA foreign_keys = ON`)
- **Data Processing**: Pandas, NumPy
- **Visualization**: Plotly
- **Testing**: `pytest`

---

## 6. Application Architecture
```text
BDM-Connect/
├── app.py                          # Entry point, sidebar navigation, Demo BDM selector
├── requirements.txt
├── README.md
├── AI-USAGE.md
├── DEMO-SCRIPT.md
├── .gitignore
├── data/
│   ├── bdms.csv
│   ├── outlets.csv
│   ├── billing-monthly.csv
│   └── visit-log.csv
├── database/
│   ├── db.py                       # SQLite connection & context manager
│   ├── schema.sql                  # Normalized schema with FKs & indexes
│   └── app.db                      # Generated SQLite database (gitignored)
├── pages/
│   ├── dashboard.py
│   ├── outlet_directory.py
│   ├── outlet_detail.py
│   ├── visit_planner.py
│   ├── start_visit.py
│   ├── visit_history.py
│   └── manager_dashboard.py
├── services/
│   ├── data_import_service.py      # Idempotent CSV importer & checklist seeder
│   ├── billing_service.py          # 6-month billing metrics & classification
│   ├── priority_service.py         # Explainable priority scoring
│   ├── location_service.py         # Haversine & transparent verification status
│   └── visit_service.py            # Visit plans, lifecycle, checklists, outcomes
├── components/
│   ├── metrics.py                  # Custom CSS, KPI cards, status/priority badges
│   ├── charts.py                   # Plotly charts
│   └── checklist.py                # 5-question interactive checklist
├── utils/
│   ├── helpers.py                  # Territory normalization, date/INR formatters
│   └── validators.py               # Input & coordinate validation
└── tests/
    └── test_bdm_connect.py         # Automated pytest suite
```

---

## 7. Database Design
Normalized SQLite schema (`database/schema.sql`) with foreign keys enforced:
- `bdms` (`bdm_id` PK, `bdm_name`, `territory`)
- `outlets` (`outlet_id` PK, `outlet_name`, `territory`, `bdm_id` FK, `outlet_type`, `address`, `contact_number`)
- `billing` (`id` PK, `outlet_id` FK, `billing_month`, `billing_amount`, unique `(outlet_id, billing_month)`)
- `imported_visit_logs` (`id` PK, `visit_date`, `outlet_id` FK, `bdm_name`, `visit_status`, `notes`, `raw_source_row`) — **kept strictly separate from new app visits**
- `visit_plans` (`plan_id` PK, `bdm_id` FK, `visit_date`, `outlet_id` FK, `status`, `created_at`)
- `visits` (`visit_id` PK, `outlet_id` FK, `bdm_id` FK, `start_time`, `end_time`, `latitude`, `longitude`, `location_accuracy`, `location_status`, `qr_confirmed`, `verification_status`, `visit_status`, `duration_seconds`)
- `visit_checklist` (`id` PK, `visit_id` FK, `question`, `answer`, `notes`)
- `visit_outcomes` (`id` PK, `visit_id` FK, `issue_category`, `issue_description`, `agreed_action`, `order_received`, `order_amount`, `payment_collected`, `payment_amount`, `payment_method`, `outstanding_amount`, `followup_required`, `followup_date`, `followup_action`, `responsible_person`)
- `outlet_checklist_config` (`id` PK, `outlet_type`, `question`, `is_required`, `display_order`)
- `import_warnings` (`id` PK, `source_file`, `row_number`, `warning_message`, `created_at`)

---

## 8. Data Processing Methodology
- **Territory Mapping**: `outlets.csv` does not include a `BDM Code` column; outlets are mapped to BDMs by normalizing `Town` to `bdms.csv` `Territory` via `TOWN_TO_TERRITORY` in `utils/helpers.py`.
- **Sparse Billing**: `billing-monthly.csv` is sparse (some outlets have fewer than 6 months, while others have explicit `0` rows). Missing months are not fabricated as confirmed zero sales; metrics compute over available months and track explicit zero-billing months.
- **Mixed Date Formats**: `visit-log.csv` contains mixed date formats (`YYYY-MM-DD`, `DD-MM-YYYY`, etc.) parsed safely by `parse_mixed_date`.

---

## 9. Outlet Classification Logic
Configurable in `services/billing_service.py`:
- **NEW / UNESTABLISHED**: Fewer than 2 recorded billing months.
- **ACTIVE**: Positive billing in the latest available billing month.
- **INACTIVE**: Zero positive billing in the latest 2+ consecutive recorded months.
- **DECLINING**: Recent billing exists, but latest month declined by >= 20% compared to the previous month (or 3-month downward trend).

---

## 10. Priority-Scoring Methodology
Explainable weighted score (`0–100`) in `services/priority_service.py`:
- Consecutive zero-billing months (up to 35 pts)
- Recent billing decline % (up to 25 pts)
- Historical average billing contribution (up to 20 pts)
- Days since last recorded visit (up to 20 pts)
- Tiers: `HIGH` (`>= 60`), `MEDIUM` (`30–59.9`), `LOW` (`< 30`).
- Every outlet displays human-readable reasons (e.g., *"No billing in the last 3 recorded months"*, *"Billing declined by 35%"*, *"No visit recorded in the previous 30 days"*).

---

## 11. Assumptions
1. `outlets.csv` maps to `bdms.csv` via normalized `Town` -> `Territory`.
2. `billing-monthly.csv` does not contain an outstanding payment column, so outstanding amount is only recorded if entered by the BDM during a visit.
3. `outlets.csv` does not contain trusted outlet GPS coordinates, so distance calculation is skipped unless coordinates exist.
4. Demo-mode BDM selection in the sidebar is used in place of production authentication.

---

## 12. Known Limitations
- Browser geolocation requires HTTPS (or `localhost`) and user permission; if denied or unavailable, the BDM can continue with `UNAVAILABLE` location status.
- No production login/SSO; demo selector is clearly labeled.
- Historical `visit-log.csv` records are read-only and separate from interactive app visits.

---

## 13. Features Deliberately Excluded
- **Route optimization**: Excluded to keep focus on the core BDM visit workflow.
- **Production authentication / RBAC**: Excluded in favor of a clear demo-mode BDM/Manager switcher.
- **Automated billing confirmation from orders**: Recorded orders are stored as visit outcomes and never auto-posted as confirmed billing.

---

## 14. Installation Instructions
```bash
git clone <your-repo-url>
cd intersect
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

---

## 15. Running Instructions
```bash
streamlit run app.py
```
The app initializes `database/app.db` automatically on first run and imports the four CSV files in `data/`.

---

## 16. Testing Instructions
```bash
pytest -v
```

---

## 17. Deployment Instructions
1. Push the repository to GitHub (`.gitignore` excludes `.venv/` and `database/app.db`).
2. Connect the repository to **Streamlit Community Cloud** with `app.py` as the main file.
3. Note: Streamlit Community Cloud uses ephemeral storage, so SQLite data resets on container restart.

---

## 18. Future Improvements
- Production OAuth/SSO authentication per BDM.
- Camera-based QR scanner for outlet verification.
- Offline-first PWA support for low-connectivity field visits.
- ERP integration for live outstanding payment balances.
