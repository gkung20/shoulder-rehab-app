# Mouvement · Shoulder Rehab Studio — Agent Handoff Index

Welcome to `C:\Users\zakar\OneDrive\Desktop\shoulder-rehab-app`.
This folder (`foragent/`) contains the full technical context, clinical/biomechanical rules, active UI pipeline, and known gaps for any agent continuing work on this repository. Every statement in these docs was verified directly against the source code.

## 1. What This App Does
**Mouvement** is a camera-guided shoulder rehabilitation desktop application built on Python 3.13 + MediaPipe Tasks (`PoseLandmarker`) + OpenCV, paired with a native Edge WebView2 (`pywebview`) desktop UI served locally by Starlette + Uvicorn, and a cartoon companion **Willy** (`assets/willy/`, neural kid-pitched voice via `edge-tts` + `miniaudio`).

Patients use a standard laptop webcam (facing or side-on, **sitting or standing**, without requiring hips or wrists to fit in tight framing) to measure their **active shoulder mobility (`progressive_rom=True`)**, hold briefly at their comfortable maximum to record peak degrees, beat previous sessions' peaks, and export clinical **PDF + CSV** reports.

## 2. Environment, Commands & Strict Rules
- **Virtual environment:** `.\.env\Scripts\python.exe` (Python `3.13.15` on Windows 11).
- **Run Desktop App (new clinical WebView UI):**
  - Default launch: `.\.env\Scripts\python.exe app_live_cv.py`
  - Jump to Exercise 2 (side flexion): `.\.env\Scripts\python.exe app_live_cv.py --exercise 2 --skip-home`
  - Select external/virtual camera (e.g. DroidCam): `.\.env\Scripts\python.exe app_live_cv.py --camera 1`
  - Open in system browser instead of native WebView: `.\.env\Scripts\python.exe app_live_cv.py --browser`
  - Run legacy OpenCV desktop UI: `.\.env\Scripts\python.exe app_live_cv.py --legacy`
- **Lint & Test Verification:**
  - Lint: `.\.env\Scripts\python.exe -m ruff check .` (must return `All checks passed!`)
  - Full tests: `.\.env\Scripts\python.exe -m pytest tests/ -q` (~459 tests, ~2.5 min)
- **Strict User & Repo Constraints:**
  1. **Never `git commit` or `git push`** unless the user explicitly asks (`"only push i say so"`).
  2. **Licence Guard (`tests/test_licences.py`):** Every package in `requirements.txt` must appear in bold (`**[pkg]**`) in `docs/licences.md`, and every tracked asset folder containing images/audio/3D/JS files must also be listed in `docs/licences.md`.
  3. **No raw emojis / AI-style cartoon blobs in web UI:** Always use real **Lucide** (`lucide@0.469.0`) vector icons, **Chart.js** (`chart.js@4.4.7`, with inline SVG fallback), and genuine project sprites (`assets/willy/` & `assets/silhouette/`).
  4. **Never revert progressive ROM, elbow-only tracking, seated/half-belly-up support, or side-on screen-glance tolerance.**

## 3. Reading Map (`foragent/`)
1. [01_ARCHITECTURE_AND_FILES.md](file:///C:/Users/zakar/OneDrive/Desktop/shoulder-rehab-app/foragent/01_ARCHITECTURE_AND_FILES.md) — Complete file map, dual runtime stacks, persistence (`123456` & `456123`), and hardware capture/threading.
2. [02_BIOMECHANICS_AND_DETECTION.md](file:///C:/Users/zakar/OneDrive/Desktop/shoulder-rehab-app/foragent/02_BIOMECHANICS_AND_DETECTION.md) — Geometry, `SessionProcessor` front vs side math, progressive ROM hold-at-max state machine, calibration, and silhouette rules.
3. [03_PIPELINE_STATE_AND_UX.md](file:///C:/Users/zakar/OneDrive/Desktop/shoulder-rehab-app/foragent/03_PIPELINE_STATE_AND_UX.md) — `RehabController` stages, REST/WS/MJPEG API, animated Willy PNG + speech synthesis, and laptop UI layout structure.
4. [04_KNOWN_GAPS_AND_ROADMAP.md](file:///C:/Users/zakar/OneDrive/Desktop/shoulder-rehab-app/foragent/04_KNOWN_GAPS_AND_ROADMAP.md) — Concrete edge-case bugs, missing flow steps (sitting/standing prompt on login, synced Willy speech bubble, camera switch recovery, side-view hip-flicker fix), and next design choices.
