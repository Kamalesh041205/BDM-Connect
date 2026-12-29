# BDM Connect — 5-Minute Project Explanation & Demo Script
**Intersect Internship Recruitment Challenge**

> **Central Message:** *"BDM Connect is not just a visit-tracking dashboard. It is a practical tool designed to help Business Development Managers understand their outlets, conduct meaningful business discussions, and record actionable business outcomes."*

---

## Scene 1: Introduction (00:00 – 00:40)
- **Visual**: Clean opening title (`BDM CONNECT — Retail Outlet Visit Management System`, subtitle: `Making Every Retail Visit Meaningful, Measurable and Actionable.`), transitioning to the live `My Dashboard` view.
- **Narration**:
  > "Hello everyone. Today, I am presenting BDM Connect, a retail outlet visit management system developed as part of the Intersect internship challenge.
  >
  > The business distributes Apple iPhones across Tamil Nadu and manages approximately 800 retail outlets through 12 Business Development Managers. However, only around 290 outlets generate billing in a typical month.
  >
  > The challenge is not simply tracking outlet visits. It is understanding whether the right outlets are being visited, whether meaningful business discussions are happening, and what outcomes those visits produce.
  >
  > That is the problem I have focused on solving with BDM Connect."

---

## Scene 2: BDM Dashboard (00:40 – 01:20)
- **Visual**: `My Dashboard` → select `BDM001 — Sundar R (Chennai)` in the sidebar → show territory, outlet counts (Active, Declining, Inactive), planned vs. completed visits, and the Outlet Attention List.
- **Narration**:
  > "My first design decision was to build the application for the Business Development Manager rather than focusing only on management reporting.
  >
  > A BDM spends most of the day travelling between retail outlets. The application should therefore help them quickly understand which outlets need attention and what actions they should take.
  >
  > The dashboard provides an overview of the assigned territory, outlet activity and important business indicators.
  >
  > Instead of manually going through hundreds of outlets, the BDM can identify inactive outlets, declining outlets and outlets that require follow-up.
  >
  > This helps the BDM prepare for visits and prioritize their time more effectively."

---

## Scene 3: Outlet Details & Billing Analysis (01:20 – 02:00)
- **Visual**: `My Outlets` → search `Anandha Enterprises` (`OA0003`) → open `Outlet Detail` → show 6-month Plotly billing chart, classification, priority reason, and previous visit logs.
- **Narration**:
  > "Next, let's look at an individual retail outlet.
  >
  > Before visiting a shop, the BDM should understand how that business has performed.
  >
  > Here, I can select an outlet and view its billing history across the available six months.
  >
  > The application processes the monthly billing data to identify important patterns, such as declining sales and periods of zero billing.
  >
  > For example, when an outlet has experienced a continuous decline or has stopped generating billing, the BDM can identify that situation before entering the shop.
  >
  > This changes the purpose of the visit. Instead of simply asking for another order, the BDM can have a more informed discussion about what is affecting the outlet's business and what support may be needed."

---

## Scene 4: Starting a Visit & Checklist (02:00 – 02:50)
- **Visual**: Click `Start Visit` → `Start a Visit` page → show selected outlet (`OA0003`), start timestamp, browser GPS capture (or graceful unavailable fallback), and the 5-question `General Trade` checklist.
- **Narration**:
  > "Now I will demonstrate the most important part of the application: the outlet visit workflow.
  >
  > Once the BDM reaches an outlet, they can start a visit directly from its profile.
  >
  > The application records the selected outlet, the BDM and the visit start timestamp. Where browser location permission is available, it also captures GPS coordinates and related location information.
  >
  > One important problem mentioned in the business requirement is that multiple outlets can be located very close to each other.
  >
  > GPS alone cannot reliably distinguish shops sharing a wall, so I treat location capture as supporting evidence rather than absolute proof of a visit.
  >
  > Next, the application displays a structured checklist.
  >
  > The checklist contains no more than five questions and is designed around the type of outlet.
  >
  > This keeps the process short and practical for BDMs who visit multiple outlets throughout the day."

---

## Scene 5: Recording Business Outcomes (02:50 – 03:30)
- **Visual**: Fill in issue category, agreed action, optional test order amount & payment collected, follow-up date (`>= today`), review summary, and click `Complete Visit`.
- **Narration**:
  > "Completing the checklist is only one part of the visit.
  >
  > The BDM must also record what actually happened during the discussion.
  >
  > The application provides fields to capture business challenges, issues identified and actions agreed with the outlet owner.
  >
  > The BDM can also record whether an order was received, the order amount, payment collected and any required follow-up.
  >
  > This is important because the company does not simply want to know whether a visit took place. It wants to understand what resulted from that interaction.
  >
  > Once the information has been reviewed, the BDM can complete the visit.
  >
  > The application saves the visit details so they can be accessed later."

---

## Scene 6: Visit History & Management Visibility (03:30 – 04:05)
- **Visual**: `Visit History` → expand newly completed visit under **Application Visits** (separate from **Imported Historical Logs**) → switch to `Manager Overview`.
- **Narration**:
  > "After completing a visit, the BDM can access the interaction through the visit history.
  >
  > The saved record provides visibility into when the visit started, when it ended, what was discussed, what actions were agreed upon and whether an order or payment was recorded.
  >
  > This also gives management a better understanding of outlet coverage and BDM activity.
  >
  > An important distinction in the system is that a submitted visit record and captured GPS information are not automatically treated as proof of conversation quality.
  >
  > The goal is to improve transparency and accountability while maintaining an honest representation of the available evidence."

---

## Scene 7: Technology & Architecture (04:05 – 04:30)
- **Visual**: Clean architecture slide/graphic (`CSV DATA → PANDAS → PYTHON LOGIC → SQLITE → STREAMLIT UI → BDM & MANAGER`) with stack badges (`Python`, `Streamlit`, `SQLite`, `Pandas`, `Plotly`).
- **Narration**:
  > "From a technical perspective, I used Python and Streamlit to build the application, Pandas for processing the supplied datasets, SQLite for persistent storage, and Plotly for visualizing billing and business performance.
  >
  > I chose this stack because it allows me to develop and demonstrate a functional application quickly without introducing unnecessary infrastructure complexity.
  >
  > The application separates data processing, database operations and interface components to keep the implementation maintainable."

---

## Scene 8: Deliberate Exclusion & Future Improvements (04:30 – 04:55)
- **Visual**: Clean slide with **Deliberately Excluded** (`Advanced automated route optimization`) and **Future Improvements** (`QR-code outlet verification`, `Offline visit recording`, `Advanced route optimization`, `Production-grade authentication`, `Inventory & billing ERP integration`).
- **Narration**:
  > "Given the eight-hour development constraint, I deliberately prioritized the core BDM visit experience over implementing a complex automated route optimization engine.
  >
  > I wanted to make sure that outlet insights, structured discussions and visit outcome recording worked as one complete flow before adding more advanced capabilities.
  >
  > In the future, I would improve the application with stronger outlet verification through QR codes, offline visit recording, advanced route planning and integrations with inventory and billing systems."

---

## Scene 9: Closing (04:55 – 05:00)
- **Visual**: Return to `My Dashboard` with closing overlay: `BDM CONNECT — Making Every Retail Visit Meaningful, Measurable and Actionable.`
- **Narration**:
  > "Thank you for watching my demonstration of BDM Connect."
