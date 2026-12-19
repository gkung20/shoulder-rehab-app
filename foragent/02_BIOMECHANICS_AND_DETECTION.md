# Biomechanics, Calibration & Progressive ROM Detection

This document captures all clinical/CV behaviors currently enforced in `SessionProcessor` (`src/session_processor.py`), `CalibrationManager` (`src/calibration.py`), `RepetitionStateMachine` (`src/state_machine.py`), and `RulesEngine` (`src/rules_engine.py`).

## 1. Exercises Included in Default Assessment
Defined in `src/app_backend.py`:
- `EXERCISES_ORDER = ("abduction", "flexion")`
- `FIXED_REPS = 2` (2 reps per exercise; no rep-count selection UI).
- `HIGH_PAIN_THRESHOLD = 7` (pain `0..3` normal, `4..6` sets `gentle_mode = True`, `7..10` triggers rest warning prompt).

| Order | Exercise ID | Camera View | Angle Measured | Key Framing Requirement |
|---|---|---|---|---|
| 1 | `abduction` (`config/exercises/abduction.yaml`) | `front` (facing webcam) | Angle at shoulder between trunk/shoulder-line reference and `shoulder -> elbow` | Both shoulders visible (`width > 0.05`) + working shoulder & elbow visible (`dist > 0.02`). Hips & wrists are **optional**. |
| 2 | `flexion` (`config/exercises/flexion.yaml`) | `side` (active shoulder nearest camera) | Angle at shoulder between same-side trunk (`shoulder -> hip` or vertical drop) and `shoulder -> elbow` | Active side shoulder + elbow visible (`side_trunk_length` >= shoulder->ear proxy). Hips & wrists are **optional**. |

*(A third YAML `config/exercises/both_arms.yaml` exists for legacy settings & tests, not used in the default 2-exercise assessment flow.)*

## 2. Landmarks & Tight-Framing Adaptations (Elbow-Only, Sitting Friendly)
Previously, close webcams triggered false "part of your arm wasn't visible" blockers when wrists or hips fell below the frame edge. Current rules in `src/session_processor.py` and `config/exercise_config.yaml`:
- `min_landmark_visibility = 0.45` (`config/exercise_config.yaml`).
- **Wrist-Free Counting:** Abduction/flexion angle uses `shoulder -> elbow` (`SIDES[arm][:3]`), NEVER requiring the wrist. If the wrist leaves frame, `raw["elbow"]` stays `None`, `unmeasured.add("coude")`, and the rep is NOT flagged `INDETERMINE` or "arm hidden".
- **Seated / Half-Belly-Up Support & Seated Chair Silhouette (`abduction` & `src/silhouette.py`):**
  - Visually (`draw_silhouette(..., seated=True)` & `render_3d_stage(..., seated=True)`), seated mode crops the 3D silhouette above lap height (`reach ~0.94` front / `0.90` side), centers chest/shoulder scale comfortably for laptop desks (`min_scale=0.65, max_scale=1.45`), and blends a subtle translucent chair backrest/seat contour behind the torso on both front and side views.
  - If hips are visible & long enough (`torso_ok = visible(torso) and dist(sh, hip) > 0.1`), uses `calculate_abduction_angle(sh, hip, elbow)` (`mode = "torso"`).
  - If hips are off-screen (seated at laptop desk), falls back cleanly to `mode = "shoulders"` (`calculate_shoulder_reference_angle(L_sh, R_sh, sh, el)`), computes `lean = max(0, shoulder_line_tilt - 5.0)` when `ears_ok or plan.seated`, sets `upper_body_ok = True` and omits 3D hip-plane drift (`unmeasured.add("derive 3D")`), avoiding false `CADRAGE SERRE` penalties.
  - Note: Once calibrated as `"torso"`, losing hips mid-rep cleanly cancels current rep (`self.finish()`), switches baseline `reference_mode = "shoulders"` so mid-movement reference shifts can't corrupt peak degrees.
- **Side-View / Screen-Glance Tolerance (`flexion`, `side_check` lines 95-125):**
  - `SIDE_ON_MAX_RATIO = 0.65` (`shoulder_width / seen_trunk`): allows turning ~30-55 deg toward the laptop screen without rejecting as `Cue.SIDE_ON`.
  - **3D Depth Override:** If `world_landmarks` shows clear front-to-back shoulder depth (`abs(w_sh.z - w_far.z) > 0.14`) and `ratio <= 0.72`, `depth_turned = True` overrides the 2D `SIDE_ON` block!
  - `side_trunk_length` (in `src/geometry.py`) works even when hips are invisible while seated by falling back to ear-shoulder-scaled trunk length -> `_process_side` falls back to `mode = "vertical"` (`Point2D(sh.x, sh.y + trunk_len)`), omits `"tronc"` and `"derive 3D"`, and locks `baseline.reference_mode = "vertical"` (one-way fallback: if calibrated as `"torso"` and hips drop out, calls `self.finish()` + `self.smoother.reset_all()` and stays `"vertical"` so seated hip visibility flicker never shifts angles mid-rep).
  - **Brief Occlusion Grace:** `_count()` (lines 470-477) holds `_last_valid_raw` for `<= 0.20s` during an active phase (`RISING`/`HOLD`/`LOWERING`) on brief landmark drops (except directional errors `SIDE_ON`, `WRONG_SIDE`, `FACE_CAMERA`).
  - **Extension Guard:** Line 435 clamps `angle = 0.0` if elbow swings behind the nose (posterior extension instead of forward flexion).

## 3. Calibration & Wide-Profile / Stiff-Shoulder Adaptation
- Duration: `3.0s` default (`calibration.duration_sec` in `exercise_config.yaml`).
- In `SessionProcessor.__init__` (`progressive_rom=True`):
  - Calibration ceiling = `max(45.0, rest_threshold_deg, target_min_deg - 15.0)` -> accepts a relaxed resting arm up to **45 deg** (handles broad/heavier body profiles and stiff injured shoulders where the arm cannot hang flat against the ribs).
- `_adapt_rest(resting)` (lines 229-231):
  - Sets `rest = min(50.0, max(14.0, (resting + 6.0) if resting is not None else 14.0))` and `rise = rest + 5.0`.
  - Benefit: Even a limited post-accident lift peaking at ~30 deg triggers `RISING` above `rise` and closes cleanly below `rest`.

## 4. Progressive ROM Hold-at-Max State Machine
Unlike fixed-target rehab (`target_min_deg = 80..100`), `RehabController` initializes `SessionProcessor(..., progressive_rom=True)`:
1. Patient lifts to whatever comfortable maximum angle they can reach (no minimum target goal required).
2. `RepetitionStateMachine.update()` (lines 179-191 of `src/state_machine.py`):
   - Tracks `_recent_angles` over `hold_window = max(0.45, min_hold_time_sec)` (`0.5s` in YAML).
   - While `RISING`, once `span >= hold_window`, `max(angles_win) - min(angles_win) <= 5.5` deg, and `current_angle >= _current_peak_angle - 5.5`, enters `ExercisePhase.HOLD`, fills `HOLD` duration to `min_hold_time_sec`, and triggers `Cue.HOLD_DONE_LOWER` ("Peak recorded! Lower slowly").
3. Patient lowers below `rest_threshold_deg` -> completes repetition (`target_reached = True` if hold satisfied or peak >= `rising_start_deg`).
4. `RulesEngine.evaluate_repetition(..., progressive_rom=True)` (lines 186, 241-262):
   - Skips `ERR_INSUFFICIENT_ROM` / `ERR_OVERSHOOT_ROM` errors!
   - Scales concentric/eccentric speed checks dynamically with `speed_scale = min(1.0, max(0.20, excursion / 55.0))` so gentle 25-35 deg movements aren't penalized for short excursion duration.
5. `session_store.previous_best_peak(ex_id, arm, directory=sdir)` retrieves the patient's historical maximum; UI & `draw_silhouette` show a golden marker/arc for previous best vs live angle (`+delta deg`).
