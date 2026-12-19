# Merge notes: fusion-1 "Marwane first"

Branch `fusion-1-marwane-first`, started from `marwanes-branch` (2d6126e), with
`git merge --no-ff origin/zakaria-ver` (a6de1fe) on top. Both histories are kept.

## Strategy

`marwanes-branch` is the reference: every behaviour and fix of Marwane's stays.
Zakaria's features come in as additions: the Rehab Studio web UI (`RehabController`,
`src/web_server.py`, `src/ui`), several patients with codes, progressive range of motion,
the Edge neural voice, the seated guide and chair silhouette, the 3D exercise preview,
i18n and the dashboard visuals. Where both branches changed the same behaviour, Marwane's
version wins and Zakaria's code is adapted. Zakaria's one-sided changes are kept unless they
contradict a change or test of Marwane's, change a default named by the strategy (UI, voice,
YAML values, body), or switch the desktop app to progressive mode. Every drop is listed below.

## What you get

| | Default | Opt-in |
|---|---|---|
| App | OpenCV desktop app with Willy (`python app_live_cv.py`) | Rehab Studio: `--web` (pywebview window), `--browser` (implies `--web`). `--legacy` still means the desktop app. |
| Counting | The physio's target zone | `--progressive` in the desktop app; always progressive in the studio |
| Voice | Recorded clips, then Piper, then Windows | `audio.backend: edge` (online Edge neural voice) |
| Coaching | YAML profile (`essential`, a result every 5 reps) | The studio applies `WEB_COACHING` (`complete`, every rep) |
| Silhouette | `makehuman-male` | The studio picks the body from the patient's sex |

`--exercise` and `--skip-home` work in both apps.

## The 5 conflicts

| File | Decision | Why |
|---|---|---|
| `src/calibration.py` | Zakaria's optional hip (`side_trunk_length`, reference on the vertical, lean `None` without a hip, mode `vertical`) together with Marwane's side-on jitter tolerance (stray frames, trimmed spread, side limits, journal line). | Both are needed. A missing lean could no longer pass `lean > max_lean_deg` or the `%.1f` log format, so those are now guarded (that would have been a crash). |
| `src/dashboard.py` | Marwane's structure (copy only when details are drawn, `_draw_diagnostic`, mirroring) plus Zakaria's `lang` for the silhouette. | Each side added something different. |
| `src/session_processor.py` | Both sides kept in the merge commit: hip stand-in flag, progressive rules engine, side-on journal, rep journal line, session best. The side view was then reduced to one mechanism (trap 2). | |
| `src/speech.py` | `create_speech_backend(..., recorded=True, edge_voice=None)`: backend `edge` builds Zakaria's `EdgeNeuralSpeech`; otherwise Marwane's clips + Piper/Windows. | Voice order of the strategy. |
| `tests/test_flexion.py` | Every test from both sides, with both sides' assertions in `test_a_hidden_side_or_elbow_is_asked_for`. | |

## The 12 traps

1. **Rep filter vs progressive ROM.** Marwane's gesture filter stays. In progressive mode the minimum peak is now `rising_start + 5°` (the rest/rise hysteresis), not 40 % of the way to the physio's target. The 1 s minimum is judged on real time: the hold credit given at a steady peak no longer counts as time spent. At the merge commit, 3 studio tests failed on this (peaks of 30–37° were ignored, "minimum 43"). Normal mode is unchanged.
2. **Two hip-not-visible mechanisms.** Kept: Marwane's stand-in hip on the vertical (`seated_side_landmarks`). Removed from `_process_side`: Zakaria's vertical mode, its one-way lock and the head-based trunk length used for measuring. Frames and repetitions that use the stand-in are labelled `vertical`, and the calibrator calibrates `vertical` with no lean. A trunk line under 0.1 asks for the side again (Marwane's rule). Zakaria's extras stay: in `side_check`, the head/upper-arm trunk estimate (it judges the view, it doesn't measure), the 0.65 ratio and the depth override; in `_count`, the 0.2 s occlusion grace.
3. **Calibration.** Marwane's jitter tolerance and Zakaria's optional hip, with the `None` guard (see the conflicts table). `update(..., hip_assumed=True)` tells the calibrator that the hip is a stand-in.
4. **Voice.** The order is clips, then Piper/Windows; `edge` is opt-in. Edge's offline fallback now uses `recorded=False`: the clips are an adult man's voice, and Edge's is a child's voice, so mixing them would switch voices in the middle of a session. The contracts (`set_speed`, `say(text, cancel, on_start)`, `close`, `prefetch` through getattr, lip sync) are unchanged.
5. **Dead clips.** The lines with a clip are back to Marwane's wording in both languages: E3.01 (+both), E3.13, E3.14, E4.02 (+both), E4.03–E4.06, E6.04, and also **E5.04**. The brief did not list E5.04, but its clip "Movement 3 done. I couldn't check everything." is never said with Zakaria's wording. All 240 clips can be played again.
6. **Default body.** `makehuman-male` everywhere: `patient_buttons` used to default to `classic` (Zakaria's); this is now tested.
7. **Extension guard.** Marwane's guard (clamp only when the elbow is behind the body and below the shoulder) is in the single `_process_side`. It is now also tested from the vertical, with the hip hidden.
8. **Physio upper target.** Still reported in normal mode (Marwane's test). Progressive mode skips the target range on purpose and records the peak (new test).
9. **Licences.** `src/ui` is listed as team code, with Lucide (ISC) and Chart.js (MIT) loaded from the CDN. edge-tts, miniaudio and pywebview were already in bold, and `assets/willy/voices/en` was already listed. The baseline failure `['src/ui']` is fixed without changing the test.
10. **Journal.** `main()` calls `app_log.setup()` before it chooses the UI, and uvicorn's logging setup keeps the `mouvement` handlers. A new test checks that the studio's `mouvement.reps`, `mouvement.calibration` and `mouvement.profil` lines reach the journal.
11. **starlette / uvicorn.** Now declared in `requirements.txt`, together with `websockets`, which uvicorn needs for the studio's `/ws/state`. The versions are the ones already installed; their licence rows are now in bold.
12. **Shared YAML.** Marwane's values are back: `backend: auto`, `min_interval 8`, `cooldown 40`, `essential`, `warning 1.5`, `announce 5`, `min_landmark_visibility 0.60`. Zakaria's `edge_voice` and `edge_voice_en` keys are added. One deviation, for the studio only: with `essential` it would never say "peak recorded, lower", and with a result every 5 reps a 2-rep protocol would stay silent. So `RehabController` applies `WEB_COACHING` (Zakaria's values) on top of the configured voice. At 0.45, Marwane's `test_nothing_is_tracked_when_the_shoulder_is_hidden_too` failed.

## Other files changed on both sides

I checked `src/desktop_app.py`, `src/home_screen.py`, `src/silhouette.py`, `src/state_machine.py` and `docs/licences.md`: Marwane's changes survived the auto-merge (PersonLock `side_on`, the session summary from the last record, gentle sets after "J'ai mal", the cached home background, the default body).

## Kept, changed, dropped

- **From Marwane:** everything, including the gesture filter, the side-on diagnostics and journal, the stand-in hip, the jitter tolerance, the recorded clips first, the YAML values and the default body.
- **From Zakaria, kept:** the studio (web server, UI, patient store, 2-rep assessment), progressive ROM (studio, and desktop with `--progressive`), Edge voice (opt-in), the seated guide and chair silhouette, exercise preview and GuidedProgram, i18n, dashboard and results visuals, previous-best and E6.17, new lines and variants, `side_check` extras, occlusion grace, the seated front view (shoulder-line lean), HOLD_DONE_LOWER over warnings, CLAHE on dim frames, pose confidence 0.45, DSHOW only on camera 0, IDLE_AFTER 45/60, the `--exercise` aliases.
- **From Zakaria, changed:** the studio is no longer the default UI (`--web`); the desktop app is not always progressive; the studio keeps its coaching profile in code (`WEB_COACHING`) instead of the shared YAML; the Edge fallback has no clips; the YAML backend is `auto` and visibility is 0.60.
- **From Zakaria, dropped:** the rewording of the 10 lines that have a clip (12 texts with the `both` variants); the side view's one-way vertical lock, its separate vertical mode and the use of the head-based trunk length to measure (one mechanism, trap 2).

## Tests

- `ruff check .`: `All checks passed!`
- `pytest -q -p no:cacheprovider` (with `MOUVEMENT_DATA_DIR` and `MOUVEMENT_EXPORT_DIR` set to a scratch folder): `503 passed in 210.42s (0:03:30)`
- Baselines: marwanes-branch 459 passed; zakaria-ver 1 failed, 460 passed; merge commit (before the trap fixes) 7 failed, 480 passed.
- **Added (16 tests):**
  - `test_state_machine`: progressive counts a stiff patient's 30° attempt that normal mode drops; progressive still ignores waves, flicks and a hold-credit scratch.
  - `test_flexion`: side calibration without a hip is `vertical` and tolerates jitter; a raised arm without a hip is refused and written to the journal with `inclinaison ?`; the vertical label and standing INDETERMINE; a trunk line that is too short; the extension guard from the vertical.
  - `test_new_pipeline`: the studio's journal lines.
  - `test_edge_speech`: voice order and the Edge fallback without clips.
  - `test_cli_modes` (new file, 5 tests): the UI choice, refused combinations, `main()` dispatch, the desktop progressive switch.
  - `test_silhouette_bodies`: the defaults agree.
  - `test_rules_engine`: progressive records the peak, normal mode reports the upper target.
- **Changed on purpose:**
  - `test_flexion::test_seated_side_flexion_works_without_visible_hips_and_with_slight_turn` now runs seated, as its comment says. Standing without a hip is INDETERMINE by Marwane's design.
  - `test_new_pipeline::...hip_stability`, step 5: there is no one-way lock any more. Calibration is `vertical`, a frame with a hidden hip is `vertical`, and a frame with a seen hip is `torso`.
  - `test_edge_speech::test_config_accepts_edge_backend_and_voices`: the YAML backend is `auto`, and `edge` is still accepted.
  - `test_ui_upgrades::test_complete_voice_guidance...`: it checks the studio's profile (`web_audio_settings`); the YAML stays `essential`.
  - `test_recorded_voice::...every_visit_sections_are_recorded`: E3.15, E3.16 and E6.16 are added as "not recorded yet".
  - `test_patient_controls`: back to Marwane's calls without a flag. The desktop app is the default again; Zakaria had added `--legacy`.

## Known issues and risks

- In the Rehab Studio, Lucide and Chart.js come from a CDN, so offline the page loses its icons and charts.
- `constraints-windows-py313.txt` does not pin Zakaria's new packages (edge-tts, miniaudio, pywebview and their dependencies). Regenerate it, with licence rows, on the next clean install.
- In progressive mode nothing warns above the physio's upper target, neither live nor after the movement (Zakaria's design, kept).
- Per-frame stand-in hip: a hip that MediaPipe imagines under a desk with visibility ≥ 0.60 is used for that frame (the trunk line instead of the vertical). Zakaria's lock avoided that; the 0.60 threshold makes it rarer.
- Flexion's setup line now uses Zakaria's `E3.01.forward` variant, which has no clip yet: the synthetic voice says it until it is recorded.
- The pose confidence went down to 0.45 (Zakaria's), for both apps. Watch for false detections with two people in the frame.

## Clips

- **To re-record:** none. All 240 clips match the lines again.
- **To record (new English lines):**
  - S3.11, E3.01-forward, E3.15 (+both, +forward), E3.16, E6.16 (+forward), P1.01, P1.02, P1.03 (right / left).
  - Lines with a placeholder, optionally one clip per value like E5.04's: P1.04, E5.04-forward, E6.17.
- If Zakaria's wording is adopted later, these clips would need re-recording: E3.01, E3.01-both, E3.13 (its own wording; the old sentence stays used by E3.08-forward), E3.14, E4.02, E4.02-both, E4.03, E4.04, E4.05, E4.06, E5.04 and E6.04.

## Questions

- **For both:**
  - Should the side view without a hip lock to the vertical for the whole calibration (Zakaria) or decide frame by frame (Marwane, kept)?
  - In progressive mode, should going above the physio's upper target warn?
- **For Marwane:**
  - Should the studio become the default one day?
  - E3.13 still asks for the hip, although neither mechanism needs it now: re-record it with "shoulder and elbow"?
- **For Zakaria:**
  - Is `WEB_COACHING` (your old YAML values in code) right for the studio?
  - Is a plain Piper fallback (no clips) right for Edge?
  - Is `--progressive` in the desktop app useful, or should progressive stay studio-only?
