# BDM Connect — Screen Recording & Assembly Plan

## 1. Pre-Recording Setup
1. Start the real application locally:
   ```powershell
   .\.venv\Scripts\activate
   streamlit run app.py
   ```
2. Open the local Streamlit URL (`http://localhost:8501`) in Chrome/Edge at **1920 × 1080**, **100% zoom**, with bookmarks bar and desktop notifications hidden.
3. Configure **OBS Studio** (or Loom / Windows Game Bar) to record at **1920 × 1080, 30 FPS**, capturing the browser window + your microphone.

---

## 2. Exact Navigation & Real Data to Show
- **Actual Navigation Labels in `app.py`**:
  1. `My Dashboard`
  2. `My Outlets`
  3. `Outlet Detail`
  4. `Visit Planner`
  5. `Start a Visit`
  6. `Visit History`
  7. `Manager Overview`
- **Real CSV Records to Use**:
  - **BDM**: `BDM001 — Sundar R (Chennai)` (from `data/bdms.csv`)
  - **Outlet**: `OA0003 — Anandha Enterprises` (`General Trade`, `Chennai`, from `data/outlets.csv`)

---

## 3. Combining Recording + Subtitles into `BDM_Connect_Demo.mp4`
If you record raw screen + audio in OBS as `raw_demo.mp4` and want to burn in `BDM_Connect_Subtitles.srt`:
```bash
ffmpeg -i raw_demo.mp4 -vf "subtitles=video_submission/BDM_Connect_Subtitles.srt:force_style='FontName=Arial,FontSize=20,PrimaryColour=&HFFFFFF&'" -c:a copy video_submission/BDM_Connect_Demo.mp4
```
(Or upload `BDM_Connect_Demo.mp4` and `BDM_Connect_Subtitles.srt` together on YouTube/Vimeo/Google Drive.)
