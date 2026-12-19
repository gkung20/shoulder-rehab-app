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
- **[FIXED] Seated Mode Silhouette & 3D Preview Chair Guide (`src/silhouette.py`, `src/exercise_preview.py`, `src/app_backend.py`):**
  When `seated=True`, both live camera silhouette and 3D Preview crop above lap height (`reach ~0.94`/`0.90`), accept laptop desk scale (`0.65..1.45`), and blend `_draw_chair_guide()` behind the torso on front and side views.
- **[FIXED] Snug Willy Speech Bubble Spacing (`src/ui/styles.css`):**
  Removed `justify-content: space-between` / stretched gaps so speech bubbles with bordered tails sit directly above/beside Willy across Auth, Check-In, Rest Summary, Live Studio, and Summary.
- **[FIXED] Single-Spoken-Cue Deduplication & `CAL_SHOULDERS_LOW_VISIBILITY` Fix (`src/app_backend.py`):**
  Tracks `_spoken_cues_in_ex` and `_last_spoken_hold_rep` so Willy speaks each distinct warning/framing cue once per exercise without nagging repeats (keeping the text in his bubble), and fixed `Cue.CAL_SHOULDERS_LOW_VISIBILITY` in `_instruction_copy()`.

- **[FIXED] Calm live studio: no more flashing (`src/live_stabilizer.py`, `src/app_backend.py`, `src/ui/`):**
  - Everything the patient sees or hears in `exercise` goes through `Settled` debouncers: a new instruction must persist (`SETTLE_SEC`: phase 0.2 s, framing 0.8 s, posture warning 0.9 s) and stays ≥ 1 s; "Recorded!" and pause are urgent (instant). Alignment (silhouette rim and status pill) and the tracking status are settled the same way. **Never feed raw per-frame cues to the UI or voice again.**
  - Calibration skips refused frames for `REJECT_GRACE_SEC = 0.35` before restarting (`src/calibration.py`), so one dropped detection no longer resets the 3 s bar. `CAL_MOVED` still restarts at once.
  - `PersonLock` is now wired in the web backend (`RehabController._choose_person`): one person in view is always used; with two, the patient's last place wins, else the biggest body.
  - CLAHE dim-light boost has hysteresis (on < 85, off > 95 luma).
  - Willy speaks from the settled instruction only (`_coach`, `_speak_result`) with lines `R1.xx`–`R4.xx` in `lines.yaml` written for progressive ROM (no "target slice"). `shared_script().variant` is set per exercise (flexion = `forward`). The last movement's line is no longer cut off by `audio.silence()` at exercise end.
  - Willy's PNG key quantizes the idle bob/sway; the page breathes him with CSS and swaps sprites only after `Image.decode()`.
  - UI: one large instruction banner on the video + Rest/Lift/Pause/Lower phase track; Willy's bubble shows only what he said. Text is written only when it changes; translations run only on a language change; `history` is cached and sent only to screens that show it.
  - Tests: `tests/test_live_calm.py`.
- **[FIXED] The silhouette follows the patient (`src/silhouette.py`, `RehabController.process_frame` / `render_live_jpeg`):**
  - `fit_front` / `fit_side` measure the patient's shoulders (side-on: working shoulder + trunk length); `BodyFit` smooths it (glides, ignores jitter, keeps the place 1.2 s when lost). `draw_silhouette(..., place=..., tone=...)` scales the MakeHuman frames onto the patient (cached in ~1.2% scale steps).
  - The silhouette's arm is the patient's measured angle (no more pacing body to chase). Green (`tone="tracked"`) when tracked, amber when they'd be cut off, faint grey "sit here" placeholder at the old ideal position while nobody is seen. No chair box once fitted.
  - Position tips only when the elbow/body would leave the picture (`framing_tip_front` / `framing_tip_side`, elbow reach not hand reach, since wrists are optional). `patient_alignment` / `side_alignment` stay for the legacy UI.
  - Tests: `tests/test_silhouette_fit.py`.
- **[FIXED] What counts as a rep (`RehabController.rep_counts`, `state_machine.py`):** lift → hold at the top (≥ `min_hold_time_sec`) → back to rest. Any comfortable height counts; beating the record is a bonus, never required. Speed/posture remarks don't stop it counting (they become the tip). Up-and-straight-down is not logged: amber "Not counted" toast + Willy R5.01 (R5.02 when it repeats). Logged reps are numbered 1, 2 without gaps. Fix: a pause on the way up no longer swallows the rest of the climb as "hold" (which caused false "too fast" flags).
  - Tests: `tests/test_rep_counting.py`.
- **[FIXED] Resting arm measured from the patient, not the trunk (wider bodies):** progressive ROM already sets rest = calibrated resting + 6° (min 14°), rise = rest + 5° (calibration accepts a resting arm up to 45°). Now the rest is also *followed*: a movement that comes back down and stays still ≤ 0.8 s near rest (within max(8°, 30% of the movement)) ends the rep and becomes the new rest (`RepetitionStateMachine.settled_rest` → `SessionProcessor._follow_rest`); "lower your arm first" clears once the arm is still 1.4 s under 45°; an arm that relaxes lower than at calibration moves the rest down. A rep needs ≥ 15° above the patient's own rest (`MIN_EXCURSION_DEG`); the first too-small shift is ignored silently, repeats get R5.03.
- **[FIXED] Pages written for a first-time patient; Willy guides them:** no pipeline strip, "Willy Coach" badges, code in the top bar, or repeated instructions. Plain wording ("I have a code" / "First time here", "Which shoulder are we working on?"), demo accounts folded away, no prefilled age, pain score never preselected, camera picker only on preview/exercise, preview = 3 numbered steps. Willy speaks R0.01 (sign-in, via `POST /api/willy/hello`, once a visit), R0.02 (sign-up form), R0.03 (new code), R0.04 (final pain question).
  - Tests: `tests/test_guided_pages.py`.

## 2. Optional Future Enhancements (Not Blocking)
- **Affected Shoulder Toggle on Check-In:** Currently affected arm (`right` vs `left`) is set at registration; adding a quick arm switcher beside Seated/Standing on `viewPain` is trivial if a patient rehabs both sides under one code.
- **Persistent Inactivity / Calibration Stall Help:** *Partly done*: Willy now says one calm tip after 12 s stuck calibrating (`R4.01`) and one nudge after 30 s at rest (`R4.02`). Still open: an on-screen troubleshooting card.
- **Pre-Session History Chart Drawer:** Let returning users open their Chart.js history curve directly from Check-In before doing today's exercises.
- **Air-Gap Offline Bundling:** Currently `lucide` and `chart.js` load from `cdn.jsdelivr.net` (with Chart.js falling back cleanly to inline SVG if offline). If fully offline Windows deployment without internet is needed, download verified UMD `.js` bundles into `src/ui/vendor/` and add MIT entries to `docs/licences.md` so `tests/test_licences.py` passes.
