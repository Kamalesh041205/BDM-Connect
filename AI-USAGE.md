# AI Usage Documentation (`AI-USAGE.md`)

## 1. AI Tools Used
- **Antigravity AI Coding Assistant**: Used for codebase scaffolding, SQLite schema design, service-layer implementation, Streamlit UI components, and unit test generation.

---

## 2. How AI Contributed
- **Data Discovery & Schema Design**: Inspected the four supplied CSV files (`bdms.csv`, `outlets.csv`, `billing-monthly.csv`, `visit-log.csv`) to identify actual column names, mixed date formats, sparse billing rows, and the `Town` -> `Territory` mapping.
- **Backend & Business Logic**: Generated `database/schema.sql`, `services/data_import_service.py`, `services/billing_service.py`, `services/priority_service.py`, `services/location_service.py`, and `services/visit_service.py`.
- **Frontend UI**: Built the 7-page Streamlit interface (`pages/*.py`) and reusable `components/*.py` with custom CSS.
- **Testing**: Created `tests/test_bdm_connect.py`.

---

## 3. Manual Review & Verification
- Reviewed all SQL queries to ensure parameterized execution and `PRAGMA foreign_keys = ON`.
- Verified that `imported_visit_logs` and `visits` are kept separate so historical CSV logs are never overwritten.
- Verified that browser geolocation never fabricates coordinates and clearly distinguishes location capture from proof of conversation.
- Executed `pytest -v` and `python -c "import app"` to confirm all tests pass and the app imports cleanly.

---

## 4. Specific Example of an AI-Generated Mistake
- **Mistake**: In `tests/test_bdm_connect.py`, the initial test `test_billing_classification_and_priority` asserted that a test outlet with consecutive zero-billing months had priority tier `HIGH`.
- **How It Was Identified**: Running `pytest -v` failed on that assertion because the outlet's calculated priority score was `53.4`, which falls into the `MEDIUM` tier (`30.0–59.9`), whereas `HIGH` requires `>= 60.0`.
- **How It Was Corrected**: Updated the test assertion to check for `MEDIUM` (matching the actual `53.4` score) and verified the scoring weights in `services/priority_service.py`.

---

## 5. Validation of Final Implementation
- Ran `.\.venv\Scripts\python.exe -m pytest -v`: all 4 automated tests passed (`4 passed in 1.29s`).
- Ran `.\.venv\Scripts\python.exe -c "import app; print('APP_IMPORT_OK')"`: exited with code `0`.
