# BDM Connect — 5-Minute Project Demonstration Video Guide
**Internship Recruitment Challenge – Intersect**

> **Central Message:** *"This is not just a visit-tracking dashboard. It is a practical tool designed to help BDMs understand their outlets, conduct meaningful business discussions, and record actionable outcomes."*

---

## 1. Timestamp-Wise Video Structure & Navigation Sequence

| Time | Section | Screen / Page | Key Action |
| :--- | :--- | :--- | :--- |
| **0:00 – 0:40** | 1. Introduction & Business Problem | `My Dashboard` (Landing) | Show app title, sidebar, and BDM-first layout |
| **0:40 – 1:20** | 2. BDM Dashboard | `My Dashboard` | Select `BDM001 — Sundar R (Chennai)`, review KPIs & Attention List |
| **1:20 – 2:00** | 3. Outlet Selection & Billing Analysis | `My Outlets` → `Outlet Detail` | Search `Anandha Enterprises` (`OA0003`), inspect 6-month chart & priority |
| **2:00 – 3:20** | 4. Complete Visit Workflow | `Start a Visit` | Start visit, GPS capture, 5-question checklist, issue/order/payment/follow-up, complete |
| **3:20 – 4:00** | 5. Visit History & Manager Visibility | `Visit History` → `Manager Overview` | Inspect saved visit record, then switch to Manager Overview |
| **4:00 – 5:00** | 6. Engineering Decisions & Future | `My Dashboard` (Architecture overlay) | Explain stack, deliberately excluded feature, and future roadmap |

---

## 2. Complete 5-Minute Narration Script (~600 Words)

### Section 1: Introduction & Business Problem (0:00 – 0:40)
"Hi, I'm presenting **BDM Connect**, a retail outlet visit management and business intelligence system built for an Apple iPhone distribution business in Tamil Nadu.

The company manages around 800 retail outlets across 12 territories through 12 Business Development Managers, yet only about 290 outlets bill in a typical month. Existing visit logs don't reliably show whether BDMs are visiting the right outlets or having meaningful business conversations.

The core problem isn't just tracking visits—it's improving the quality, accountability, and usefulness of every outlet interaction. That's why I built **BDM Connect**: a BDM-first field tool."

### Section 2: BDM Dashboard (0:40 – 1:20)
"Instead of making BDMs search through hundreds of rows, the app opens directly to **My Dashboard**. Here, I'll select **Sundar R (BDM001)**, who manages the **Chennai** territory.

Immediately, Sundar sees his assigned outlet count, how many are active, declining, or inactive, and his planned versus completed visits for today. Below that is the **Outlet Attention List**, which tells him *what to do today*—highlighting high-priority outlets with clear reasons, such as consecutive zero-billing months or a recent percentage drop. Everything here comes directly from the supplied CSV data."

### Section 3: Outlet Selection & Billing Analysis (1:20 – 2:00)
"Before walking into a shop, a BDM needs context. Let's open **My Outlets** and search for **Anandha Enterprises (`OA0003`)**, a General Trade outlet in Chennai.

Opening its **Outlet Detail** page shows its 6-month billing history on an interactive Plotly chart, month-over-month changes, average billing, and its current classification. Data-backed insights summarize the trend, and the BDM can review previous visit logs before stepping inside. When ready, I click **Start Visit**."

### Section 4: Complete Visit Workflow (2:00 – 3:20)
"This is the heart of BDM Connect: a structured, mobile-friendly visit workflow designed to be completed inside the shop.

First, I click **Start Visit**. The app generates a unique Visit ID, records the start timestamp, and requests browser GPS coordinates. If location permission is denied, the BDM can still continue—and importantly, the app never fabricates coordinates or claims GPS alone proves a conversation happened.

Next is the **outlet-type-specific checklist**. Because Anandha Enterprises is a General Trade outlet, it loads a tailored five-question checklist—kept to five items so it stays practical on the road. I'll check off the items and add a quick note.

Below that, I record the business discussion: selecting the main issue category, entering the agreed action, and logging an optional order amount and payment collected—with validation so negative numbers aren't allowed and orders aren't falsely treated as confirmed billing. Finally, I schedule a follow-up date, review the summary, and click **Complete Visit**, which calculates duration and saves everything to SQLite."

### Section 5: Visit History & Manager Visibility (3:20 – 4:00)
"Now let's open **Visit History**. The newly completed visit appears immediately under **Application Visits**, kept strictly separate from the original imported CSV logs. Opening it shows the timestamp, GPS status, checklist responses, order and payment details, and follow-up plan.

For leadership, **Manager Overview** provides territory-wise coverage, BDM activity, and individual visit inspection—clearly distinguishing captured location evidence from proof of conversation quality."

### Section 6: Engineering Decisions & Future Improvements (4:00 – 5:00)
"Technically, I built BDM Connect with **Python, Streamlit, SQLite, Pandas, and Plotly**—a fast, maintainable stack with a normalized relational schema and idempotent CSV imports.

I deliberately excluded **advanced route optimization** because my primary goal was to nail a reliable, end-to-end outlet visit workflow before adding complex routing.

For future improvements, I'd add **QR-code-based outlet verification**, stronger location verification, offline visit recording with sync, beat and route optimization, production-grade authentication, and live ERP billing integration.

**BDM Connect focuses on making every outlet visit more meaningful, measurable, and actionable. Thank you.**"

---

## 3. Shot-by-Shot Screen Recording Instructions

### Section 1 (0:00 – 0:40)
- **Screen**: `My Dashboard` (`app.py` landing view).
- **Visible**: Sidebar with **BDM Connect** title, Demo BDM selector, and clean KPI cards.
- **On-Screen Text Overlay**: `BDM Connect — Retail Outlet Visit Management` | `Problem: 800 outlets, ~290 billing/month, low visit visibility`.
- **Transition**: Move cursor smoothly to the sidebar Demo BDM dropdown.

### Section 2 (0:40 – 1:20)
- **Action**: Select `BDM001 — Sundar R (Chennai)` in the sidebar.
- **Visible**: Territory (`Chennai`), Assigned Outlets count, Active/Declining/Inactive breakdown, Today's Planned/Completed visits, and the **Outlet Attention List** with priority badges and reasons.
- **Transition**: Click **My Outlets** in the sidebar.

### Section 3 (1:20 – 2:00)
- **Action**: Type `Anandha` or `OA0003` in the search box → click **View Details** for `OA0003 — Anandha Enterprises`.
- **Visible**: Outlet profile, 6-month Plotly billing bar/line chart, classification badge, business insights, and previous visit logs.
- **Action**: Click the prominent **Start Visit** button.

### Section 4 (2:00 – 3:20)
- **Action**:
  1. Confirm `OA0003 — Anandha Enterprises` is selected → click **Start Visit**.
  2. Show generated `Visit ID`, start timestamp, and click **Capture GPS Location** (or show graceful `UNAVAILABLE` fallback if permission is blocked).
  3. Check all 5 questions in the `General Trade` checklist and add a short note.
  4. Select an **Issue Category**, type an **Agreed Action**, enter an **Order Amount** and **Payment Collected**, and pick a **Follow-up Date** (`>= today`).
  5. Review the summary and click **Complete Visit**.
- **Visible**: Success confirmation, duration calculation, and updated status.
- **Transition**: Click **Visit History** in the sidebar.

### Section 5 (3:20 – 4:00)
- **Action**:
  1. In **Visit History**, expand the newly created visit under **Application Visits** (point out that **Imported Historical Logs** are kept separate).
  2. Click **Manager Overview** in the sidebar and scroll through territory coverage and BDM activity charts.
- **Transition**: Return to **My Dashboard**.

### Section 6 (4:00 – 5:00)
- **Visible**: `My Dashboard` clean view.
- **On-Screen Text Overlays**:
  - `Tech Stack: Python • Streamlit • SQLite • Pandas • Plotly`
  - `Deliberately Excluded: Advanced Route Optimization (prioritized core visit workflow)`
  - `Future: QR Verification • Offline Sync • Route Optimization • Production Auth • ERP Integration`

---

## 4. Final Video Quality Checklist
- [ ] Resolution set to **1920 × 1080 (16:9)** at **30 FPS**.
- [ ] Clear microphone audio, no background music, no desktop notifications.
- [ ] Browser zoom at 100% so all Streamlit cards, tables, and Plotly charts are crisp.
- [ ] Deliberate, slow mouse movements; pause briefly on each key metric/chart.
- [ ] No private tokens or unrelated system windows visible.
