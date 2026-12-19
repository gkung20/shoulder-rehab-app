# Implemented Fixes & Future Enhancement Backlog

## 1. Completed Fixes (Verified in Current Codebase)
- **[FIXED] Post-Login Sitting vs Standing Prompt (`viewPain`, `src/app_backend.py`, `src/web_server.py`):**
  `pain` stage includes `Session Posture` (`Seated` vs `Standing`, `POST /api/settings/posture` & `seated` param on `submit_pain_before`) for both seeded/returning users and newly registered accounts, persisting updates back to `profile.json`.
- **[FIXED] Pain Scale Button Glitch (`src/ui/app.js`):**
  `#painScaleGrid` previously rebuilt `innerHTML` on every `140ms` WebSocket push, cancelling clicks mid-hover. Fixed via `buildPainButtons()` + `syncPainButtonsSelection()` class toggling.
- **[FIXED] High-Pain Rest Summary with Willy (`stage = "rest"`, `stop_for_pain`, `viewRest`):**
  Clicking `"Stop & Rest Today"` (`POST /api/pain/rest`) records a clinical rest check-in and presents a dedicated calming Rest Summary view with Willy instead of kicking the user back to Login.
- **[FIXED] Synced Willy Speech Bubble (`live.willy_speaking`, `state.willy_bubble`):**
  Spoken lines from `AudioCoach.speak_cue`, `speak_evaluation`, and `say` display directly inside Willy's bubble alongside lip animation; non-exercise views display `willy_bubble`.
- **[FIXED] `switch_camera()` Recovery + Manual Rescan (`src/app_backend.py`):**
  Switching cameras when initial `capture` failed (`None`) now starts `_ensure_camera_running()` cleanly during active exercise; topbar includes a Refresh Cameras button (`POST /api/settings/cameras/refresh`).
- **[FIXED] Partial Reps, Skip-All, Redo Ex 1, Signup Language, Calibration Flash, Gentle Mode Pill:**
  - `report_pain_stop()` saves partial completed reps (`partial=True`).
  - `finish_exercise_early()` skips `pain_after` directly to `summary` if `0` completed exercises exist.
  - `redo_exercise(0)` lets users retry Ex 1 from Ex 2 preview or Summary; Ex 2 preview badges Ex 1's recorded peak.
  - `signup_patient()` respects active `language` (`en`/`fr`).
  - `cal_done_flash` and specific calibration blockers (`CAL_LOWER_ARM`, `CAL_STRAIGHTEN`) clarify posture transitions.
- **[FIXED] Seated Side-View (`flexion`) Hip-Flicker Guard (`src/session_processor.py`):**
  One-way fallback locks `baseline.reference_mode = "vertical"` whenever hips are absent at calibration or drop out mid-session so flexion peaks stay stable.

## 2. Optional Future Enhancements (Not Blocking)
- **Affected Shoulder Toggle on Check-In:** Currently affected arm (`right` vs `left`) is set at registration; adding a quick arm switcher beside Seated/Standing on `viewPain` is trivial if a patient rehabs both sides under one code.
- **Persistent Inactivity / Calibration Stall Help:** After e.g. `12-15s` stuck in `CALIBRATION` or prolonged inactivity (`> 30s`), show an interactive troubleshooting hint (`Sit ~1.5m back / step sideways`).
- **Pre-Session History Chart Drawer:** Let returning users open their Chart.js history curve directly from Check-In before doing today's exercises.
- **Air-Gap Offline Bundling:** Currently `lucide` and `chart.js` load from `cdn.jsdelivr.net` (with Chart.js falling back cleanly to inline SVG if offline). If fully offline Windows deployment without internet is needed, download verified UMD `.js` bundles into `src/ui/vendor/` and add MIT entries to `docs/licences.md` so `tests/test_licences.py` passes.
