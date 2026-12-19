# Merge notes: fusion-3-best-of-both

Marwane's branch (`marwanes-branch`, 2d6126e) and Zakaria's (`zakaria-ver`, a6de1fe), fork point bb9bc62.

## Strategy: best of both

`git merge --no-ff origin/zakaria-ver` on top of Marwane's branch (merge commit bc01e64). Then one
follow-up commit per topic. Neither side wins by default. Each conflict and each silent trap was
settled in this order of priorities:

1. patient safety and correct measurements;
2. works reliably, including with no internet;
3. the best experience for the patient and the physio;
4. the smallest, clearest code.

The tests of both sides are kept. Four were changed on purpose and one test fixture was added; each
change is listed below with the reason.

## Summary of the decisions

| Question | Decision |
|---|---|
| Default UI | The web app (Zakaria's Rehab Studio). `--legacy` opens Marwane's desktop app. |
| Exercise protocol | Web: progressive range of motion (Zakaria). Desktop: the physio's targets (Marwane). |
| Voice order | `auto`: Piper "Cartoon buddy" (Tom or Ryan, pitched 1.45), then a Windows voice. Edge only with `backend: edge`. |
| Recorded English clips | Desktop app only (`audio.recorded_clips: true`). Never mixed with Edge. Not used in the web visit. |
| No hip side-on | Zakaria's `side_trunk_length` + vertical reference + one-way lock. Marwane's stand-in hip is removed. |
| Gesture filter × progressive ROM | Normal mode: Marwane's rule. Progressive mode: 5° past the rise threshold, at least 1 s, and a hold at the peak. |
| Shared settings | Marwane's calm pace in the YAML. The web visit applies `WEB_AUDIO`. `min_landmark_visibility` is 0.60. |
| Silhouette body | `makehuman-male` (CC0) by default. The web flow picks male or female from the patient's sex; the desktop tour asks (S3.11). |

## Default UI: the web app

`python app_live_cv.py` opens the web app (in a pywebview window, or the browser with `--browser`).
`--legacy` opens the desktop app. Reasons:

- **Measurements:** both UIs use the same `SessionProcessor`, so every measurement fix of this merge applies to both.
- **Safety at each visit:**
  - pain is asked before and after;
  - a pain of 7 or more offers to stop and rest, and 4 or more starts gentle mode;
  - the check-in now also states the safety rules (see "Also changed").
- **Physio and patient:** multi-patient accounts, history charts and the progressive protocol.
- **Offline:**
  - the server binds 127.0.0.1;
  - the default voice is offline;
  - the page no longer waits for the CDN.
- **Nothing is lost:** the desktop app stays complete behind `--legacy`, with the tour, the physio settings and targets, sets, accessibility and the recorded clips.

This is question 1 for Marwane and Zakaria.

## The 5 conflicts

1. **`src/calibration.py`, `_update_side`.**
   - Kept from Zakaria: the optional hip. Without the hip the lean is `None` and the mode is `"vertical"`.
   - Kept from Marwane: the jitter tolerance. A refusal needs 3 stray frames in a row. `_finalize` still trims 10 % and keeps the side limits.
   - `leaning = lean is not None and lean > max_lean_deg`, so a `None` lean can never fail the check.
   - The journal prints `?` for a value that is not measured.
2. **`src/dashboard.py`, `_render_full_camera`.**
   - Kept from Marwane: copy, mirror and the diagnostic line drawn on the picture.
   - Kept from Zakaria: the language passed to the silhouette.
3. **`src/session_processor.py`.**
   - Both sides first stacked: Marwane's stand-in hip, logging and `session_best_deg`, plus Zakaria's `_process_side`.
   - The double mechanism was then removed (trap 2).
4. **`src/speech.py`, `create_speech_backend`.**
   - Kept from Marwane: the recorded clips wrap the synthetic voice.
   - Kept from Zakaria: `backend="edge"` and `edge_voice`.
   - The final order of voices is set by trap 4.
5. **`tests/test_flexion.py`.** Both sides' tests are kept. The hidden-side test now checks both expectations:
   - a hidden hip gives partial measures, the vertical reference and no lean;
   - a hidden shoulder asks for the side.

## The 12 silent traps

### 1. Rep counting vs progressive range of motion

`src/state_machine.py`:

- **Normal mode is unchanged.** A gesture is ignored if its peak is under `rising_start + 0.4 × (target_min − rising_start)` or it lasts under 1 s.
- **Progressive mode has no target**, so that share is meaningless there. A gesture counts as an attempt when all three hold:
  - it peaks at least 5° past the patient's own rise threshold (`ATTEMPT_MIN_EXCURSION_DEG`);
  - it lasts at least 1 s;
  - the hold at the peak was detected. This is exactly what the patient is asked to do.
- **Effect:**
  - A stiff shoulder held at 30° counts (rest 14°, rise 19°, so the minimum peak is 24°).
  - A wave without a hold is ignored, with the reason in the journal ("sans maintien au sommet").
  - A half-second flick is ignored in both modes.
- **Tests** in `tests/test_fusion.py`: the same lift, wave and flick played in both modes.

### 2. Two fixes for "hip not visible side-on"

- **Kept: Zakaria's mechanism.** `side_trunk_length` estimates the trunk from the body (ear or nose, or upper arm), then the vertical reference applies, with the one-way lock.
  - The angle is measured from a body-proportional vertical and is labelled `vertical` honestly.
  - The reference never flickers in the middle of a rep.
  - The lean is never made up as 0.
- **Removed: Marwane's stand-in hip.** That is `seated_side_landmarks`, `SEATED_TRUNK_LENGTH` and `_hip_assumed`. Stacking it would have hidden Zakaria's `hip_ok`.
- **Kept from Marwane:**
  - the diagnostic line. It now describes Zakaria's mechanism: "assis: verticale utilisee", or standing "hanche non vue : verticale utilisee (inclinaison non mesuree)";
  - the `mouvement.profil` side-on log;
  - the rep journal line. It now prints `tronc ?`, `coude ?` and the reference instead of 0.
- **Kept from Zakaria:** the 3D depth override in `side_check` and the 0.20 s occlusion grace.
- **Safety rule for the lean**, which is never measured from the vertical:
  - **Seated:** the chair holds the trunk, so the lean is not a missing measure and the rep can be CORRECT (Zakaria's case).
  - **Standing:** a forward lean adds to the arm angle and cannot be seen, so the rep stays INDETERMINE (Marwane's test).
  - Zakaria's seated test now states `seated=True` (see "Tests changed on purpose").

### 3. Side-view calibration

See conflict 1. Both pieces survive:

- Marwane's stray frames, trimmed spread and side limits;
- Zakaria's vertical `ref_hip`, `lean=None` and `mode="vertical"`.

Tested side-on with the hip hidden: a lone stray frame is ignored and a real movement is refused.

### 4. Voice

- **Default `backend: auto`:** Piper "Cartoon buddy" (Tom in French, Ryan in English, pitched 1.45), then a Windows voice.
  - It works offline.
  - No text leaves the PC, as the speech module promised ("never uploads text").
  - It is one consistent voice.
- **Edge is opt-in (`backend: edge`, voices Eloise and Ana):**
  - It is one neural voice for every line. The recorded clips, an adult male voice, are never mixed with Edge's kid-pitched voice, not even in Edge's local fallback.
  - After a network failure, lines that are not in the cache use the local voice at once for 120 s (`EDGE_RETRY_SEC`). Before, each line waited about 14 s (4 s connect timeout × 3 tries).
- **Recorded English clips:**
  - Kept for the desktop app (`audio.recorded_clips: true`), where they cover the tour (S1–S8) and the fixed lines.
  - Off in the web visit (`WEB_AUDIO`). There, the numbers, results (n=2) and new lines have no clip, so every other sentence would switch between two voices.
- **Contracts kept:**
  - `set_speed`, `say(text, cancel, on_start)` and `close`;
  - Zakaria's `prefetch`, which is still called only when the engine has it;
  - lip sync through `on_start`.

### 5. Recorded clips vs reworded lines, line by line

| Line | Wording kept | Why |
|---|---|---|
| E3.01 (+both) | old | True in both apps at any moment of setup; the clip plays. The new `forward` variant is dropped. |
| E3.13 | **new** | The hip is optional now: SHOW_SIDE fires only for a missing shoulder or elbow. The screen text in `cues.py` matches. |
| E3.14 | **new** | "Sitting or standing": the old "Stand side-on" was wrong for seated patients (the web default). |
| E4.02 (+both) | old | RISE_SLOWLY is the progressive mode's rising cue, and that mode has no "target slice". |
| E4.03 | old | Same meaning; "lift a little higher" pushes; the clip plays. |
| E4.04 | old | HOLD_TARGET also plays in progressive mode, where "You reached the slice!" means nothing. |
| E4.05 | old | "Recorded!" comes before the rep is counted (it counts only back at rest). |
| E4.06 | **new** | "All the way back down to rest": a rep only completes at rest. |
| E5.04 | old | The new line names different body parts in English and French, and names the wrong ones when the hip is missing. The old line is always true. |
| E6.04 | old | Invites a break, and is true in both apps (the new one names a Pause button). The moment text follows the new idle delays (45 s or 60 s). |

### 6. Default silhouette body

- `DEFAULT_BODY = "makehuman-male"` (CC0). The profile default and the physio default are also male, and `_body_dir` compares against `"classic"` (Marwane).
- Zakaria's choice by the patient's sex is kept:
  - the web flow picks male or female from the patient's sex;
  - the tour has a sex step (S3.11);
  - a "classic" body migrates to male.
- Fixes:
  - The `use_body` docstring said it falls back to "classic".
  - The tour switches the body for the whole process, which leaked between tests. `tests/conftest.py` now resets it.

### 7. Extension guard

Marwane's fix survives inside Zakaria's `_process_side`: the angle is clamped to 0 only when the elbow is behind the body AND below the shoulder. It is covered by `test_an_arm_behind_the_body_is_not_a_flexion` and
`test_overhead_flexion_slightly_behind_shoulder_is_not_clamped_to_zero` (`tests/test_flexion.py`).

### 8. Physio upper target

- `rules_engine` skips the target checks in progressive mode on purpose. That mode measures the patient's own pain-free max, with pain asked before and after.
- Normal mode still reports a peak above `target_max_deg` (Marwane, 7fe9de4). This is tested.
- Zakaria's branch had silently made the **desktop app** progressive too. The physio's targets and upper limit, which the physio settings and results screen show, then did nothing. The desktop app is back on the physio's plan (`progressive_rom = False`), so 7fe9de4 is live again. This is tested.

### 9. Licences

- `src/ui` is listed in `docs/licences.md`: the team's code, plus Lucide (ISC) and Chart.js (MIT) loaded from the CDN at run time.
- `assets/willy/voices/en` (B7) and Zakaria's bold rows for edge-tts, miniaudio and pywebview were already there.

### 10. Logging

- `app_live_cv.main()` calls `app_log.setup()` before it chooses the UI.
- The web controller runs `SessionProcessor` in the same process. So the `mouvement.reps`, `mouvement.profil` and `mouvement.calibration` lines reach the journal in the web flow too. This is tested with the web controller's processor (progressive, seated plan).
- Not under `mouvement`:
  - `src.speech` and `src.audio_feedback`: their warnings still reach the journal (Python's last-resort handler writes to the stderr tee), but their info lines do not;
  - uvicorn's own log, at warning level, on the console.

### 11. Undeclared dependencies

`starlette>=0.46.0` and `uvicorn>=0.30.0` are added to `requirements.txt` (the bounds streamlit already requires), and their licence rows are bold. Nothing else was added.

### 12. Shared settings in `config/exercise_config.yaml`

- `audio.backend: auto` (trap 4). `edge_voice` and `edge_voice_en` stay for `backend: edge`. New key: `recorded_clips: true`.
- **Coaching:** Marwane's calm values stay shared for the desktop app's longer sets: 8 s interval, 40 s cooldown, essential mode, 1.5 s persistence, an announcement every 5 reps.
  - The web visit's 2-movement protocol needs every phase and every movement spoken. For example, essential mode never says HOLD_DONE_LOWER, and "every 5 reps" never fires with 2 reps.
  - So `src/app_backend.py` applies `WEB_AUDIO` to its coach: complete mode, every rep, 5 s interval, 15 s cooldown, 1.2 s persistence, no clips.
- **`min_landmark_visibility: 0.60`** (Marwane):
  - Marwane's side-on tuning and diagnostics were made at 0.60.
  - Half-occluded points (visibility around 0.5) jitter. At 0.45 the hidden far shoulder side-on was read as visible, and the patient was told "turn around".
  - Zakaria's 0.45 most likely helped hips half-hidden behind a desk; the vertical fallback now covers hidden hips.
- **Kept from Zakaria:** the idle check after 45 s or 60 s (it was 20 s or 30 s; calmer during rests), with his test.

## Also changed (in the spirit of the priorities)

- **Web check-in:** shows the desktop tour's safety rules (S2.02–S2.04), in English and French: never into pain; stop and press Pause on sharp pain, dizziness or breathlessness; the physio's advice comes first. The web flow had none, while it asks patients to reach their max.
- **Web page:** loads the CDN scripts `async`. Offline or behind a firewall, the page no longer waits up to the connection timeout before showing anything. `app.js` already worked without them.
- **Hold-done cue:** Zakaria's version is kept. "Now lower" wins over a warning once the hold is done. Lowering ends any compensation and the time spent at the top, and the compensation is still recorded in the rep's evaluation.

## What was kept, changed and dropped

**From Marwane:**

- **Kept:**
  - the measurement work: side-on diagnostic, `mouvement.*` journal, gesture filter, calibration jitter tolerance, extension guard, physio upper target;
  - the desktop app with its tour, physio settings, sets, accessibility and chattiness;
  - the 240 recorded clips (desktop);
  - `makehuman-male`, the calm coaching, visibility 0.60, all his tests.
- **Dropped:** the stand-in hip (`seated_side_landmarks`, `SEATED_TRUNK_LENGTH`, `_hip_assumed`).
- **Changed:**
  - the clips are no longer used in the web visit and never mixed with Edge;
  - E3.13, E3.14 and E4.06 take the new wording.

**From Zakaria:**

- **Kept:**
  - the web app (default) with its multi-patient codes, pain before and after, high-pain stop and gentle mode;
  - progressive ROM (web);
  - `side_trunk_length`, the vertical reference and the one-way lock, the depth override, the occlusion grace;
  - Edge (opt-in) with its cache and prefetch;
  - the sex step;
  - the desktop preview (GuidedProgram);
  - the new lines E3.15, E3.16, E6.16 and E6.17;
  - the 45 s or 60 s idle delay; "lower" wins after the hold.
- **Changed:**
  - Edge is not the default;
  - the chatty coaching applies to the web visit only;
  - visibility is 0.60;
  - the desktop app is not progressive;
  - the old wording for E3.01, E4.02–E4.05, E5.04 and E6.04;
  - the gesture filter in progressive mode.

## Tests

### Results

- `ruff check .`: `All checks passed!`
- `pytest -q -p no:cacheprovider` (with `MOUVEMENT_DATA_DIR` and `MOUVEMENT_EXPORT_DIR` set): `506 passed in 212.76s (0:03:32)`
- Smoke import (`app_live_cv`, `src.app_backend`, `src.web_server`, `src.desktop_app`): `imports ok` (no window, camera, browser or server opened).

The baselines were: Marwane 459 passed; Zakaria 1 failed (the `src/ui` licence row) and 460 passed. The first run after the merge gave 8 failed and 479 passed.

### Added: `tests/test_fusion.py` (19 tests)

- **Rep counting in both modes:**
  - a 30° held lift counts in progressive mode and is ignored in normal mode;
  - a wave without a hold is ignored in progressive mode, with its journal reason;
  - a half-second flick is ignored in both modes;
  - the attempt threshold follows the mode.
- **Physio upper target:** reported with a fixed target, not in progressive mode.
- **Side-on without the hip:**
  - seated is CORRECT and standing is INDETERMINE, with the diagnostic and the journal line (`tronc ?`, `reference vertical`);
  - the one-way lock after calibration.
- **Side-on calibration jitter without the hip:** a lone stray frame is ignored and a real movement is refused.
- **Voice:**
  - shared settings (offline voice, calm pace, visibility 0.60);
  - the web coach's settings and that it uses no clips;
  - the order of voices: clips with `auto`, none with `edge` or French;
  - Edge's offline breaker, and its local fallback without clips.
- **Journal:** the web visit's measurements reach the journal.
- **Web check-in:** the safety rules in both languages, and the async CDN scripts.
- **Desktop app:** follows the physio's plan (not progressive).

### Tests changed on purpose

- `tests/test_flexion.py::test_seated_side_flexion_works_without_visible_hips_and_with_slight_turn` now passes `seated=True`. Its name and comments say "seated", and only a seated patient's lean may go unmeasured.
- `tests/test_edge_speech.py::test_config_accepts_edge_backend_and_voices` now checks the default `auto` and that `edge` is still accepted (trap 4).
- `tests/test_ui_upgrades.py::test_complete_voice_guidance_speaks_phases_and_resets_across_reps` builds the coach from the web settings (`WEB_AUDIO`), which is where complete guidance now applies (trap 12).
- `tests/test_recorded_voice.py::test_the_fixed_english_lines_of_the_every_visit_sections_are_recorded`: the set of lines allowed without a clip adds the 6 lines to record, listed below.
- `tests/conftest.py`: a new autouse fixture resets the guide body between tests.

## Clips to record (English, `assets/willy/voices/en`)

- **Reworded (Zakaria's wording kept), so the old clip no longer plays:**
  - E3.13 "Show your shoulder and elbow on the camera's side.";
  - E3.14 "Turn side-on, sitting or standing, arm relaxed down.";
  - E4.06 "Lower smoothly all the way back down to rest."
- **New fixed lines:**
  - E3.15 and its `both` and `forward` variants;
  - E3.16;
  - E6.16 and its `forward` variant;
  - S3.11 "Choose your guide silhouette." (tour).
- E6.17 and E5.0x with n ≠ 3 contain a number: the synthetic voice speaks them.
- All clips are B7 test files (ElevenLabs free plan). They must be regenerated on a paid plan before they are shared.

## Known issues and risks

- **Calibration restarts:** if hip visibility hovers around 0.60 during side-on calibration, it can restart (CAL_MOVED), because two trunk estimators are mixed. After calibration, the one-way lock keeps the reference stable.
- **No upper limit in progressive mode:** the abduction band goes to 150°. The physio's ceiling applies only in the desktop app.
- **Web API on 127.0.0.1:**
  - it has 6-digit patient codes and no other hardening;
  - `/api/accounts` lists the patients;
  - any local process can call it.
- **edge-tts:** an unofficial Microsoft endpoint, under LGPL-3.0. It is opt-in.
- **Unpinned packages:** `constraints-windows-py313.txt` does not pin edge-tts, miniaudio or pywebview (in the venv: 7.4.2, 1.73 and 6.2.1).
- **`websockets`:** the web app's `/ws/state` route needs it, but it only arrives through streamlit. It was not declared, per the brief.
- **Web page offline:**
  - the two icon-only buttons (refresh cameras, mute) are blank, but their tooltips stay;
  - the history chart is missing.
- **Screen texts that still ask for the hip:** some side-on texts in `silhouette.py` and `i18n.py`, and E3.02's `forward` variant, still ask for "shoulder, elbow and hip". This is a superset; only the spoken E3.13 and the SHOW_SIDE cue were updated.
- **Thresholds:** all clinical thresholds are still placeholders, to be validated by a physiotherapist.

## Questions for Marwane and Zakaria

1. **Default UI:** is the web app as the default (desktop with `--legacy`) what you both want? The web app lacks the physio settings, accessibility and tour of the desktop app.
2. **Progressive ROM in the desktop app:** should it become a per-patient choice in the physio settings, rather than off?
3. **Upper limit in progressive mode:** should there be a hard ceiling (e.g. for post-op patients)? This is a clinical decision.
4. **Edge:** is opt-in OK? It sends Willy's lines to Microsoft and needs the internet.
5. **Clips:** regenerate the B7 clips on a paid plan, keep them for the student demo only, or drop them? Who records the 7 lines listed above (10 sentences with their variants)?
6. **Visibility 0.60:** can Zakaria re-check his seated-at-a-desk recordings at 0.60?
7. **Web API:** should the account list and the 6-digit codes be hardened before any real patient data?
