# Merge notes: fusion-2-zakaria-first

Merge of `origin/marwanes-branch` (Marwane, 2d6126e) into `origin/zakaria-ver` (Zakaria, a6de1fe),
local branch `fusion-2-zakaria-first`, 19 Dec 2026. Nothing was pushed.

## Strategy: "Zakaria first"

Zakaria's branch is the reference: its behaviour, features and defaults stay (web interface by
default and OpenCV behind `--legacy`, multi-patient codes, progressive range of motion, two
repetitions per exercise, Edge neural voice, chattier coaching, `min_landmark_visibility` 0.45,
Zakaria's line wording, Zakaria's side-on mechanism and silhouette logic). Every Marwane fix that
does not contradict it is brought in. Where only one could survive, Zakaria's won and Marwane's
code was adapted. Every drop is listed below with its reason.

Commits on top of a6de1fe:

| Commit | What |
|---|---|
| `3adac00` | The merge itself, the five conflicts resolved |
| `df36963` | Trap 1: the gesture filter with progressive range of motion |
| `0bd2539` | Traps 4-5: recorded clips as an opt-in voice |
| `9011f82` | Traps 2-3, 7-8, 10, 12: merge tests and two deliberate test changes |
| `58261cd` | Traps 9 and 11: licences (`src/ui`) and the web packages declared |
| `9c58ac3` | Docs: merge section in `docs/sprint-status.md`, README voice line |
| (this file) | MERGE_NOTES.md |

## The five conflicts

| File | Decision | Why |
|---|---|---|
| `src/calibration.py` | Marwane's side-on jitter tolerance (3 stray frames in a row before a restart, trimmed spread, side limits 4 degrees / 8%, journal lines) **with** Zakaria's optional hip: without the hip the reference is the vertical and the lean is `None`, never compared with `max_lean_deg` (`leaning = lean is not None and lean > ...`). The calibration journal line says "inclinaison non mesuree ; hanche non vue : reference verticale". | Both are fixes for the same seated/side-on problem and do not contradict; the `None` guard is needed, or a hidden hip crashes the comparison. |
| `src/session_processor.py` | **One** hip mechanism, Zakaria's (`side_trunk_length` from the hip or ear/nose/elbow proxy, angle from the vertical, one-way lock until recalibration, 3D depth override, 0.2 s occlusion grace). Marwane's stand-in hip (`seated_side_landmarks`, `SEATED_TRUNK_LENGTH`, `_hip_assumed`) is removed. Marwane's diagnostic line (`side_diagnostic`) and journal lines (`_log_side` on `mouvement.profil`, the repetition line on `mouvement.reps`) are kept and fed from Zakaria's mechanism (they now name the reference in use). Marwane's extension-guard fix merged cleanly into Zakaria's `_process_side`. | Two hip fixes would fight over the same frames (trap 2). Zakaria's covers more cases (seated and standing, a slight turn) and the web flow is built on it. |
| `src/dashboard.py` | Marwane's diagnostic drawing and copy avoidance in `_render_full_camera`, plus Zakaria's `lang=lang` for the silhouette. | No contradiction. |
| `src/speech.py` | Zakaria's `EdgeNeuralSpeech` (cache, prefetch, Piper/Windows fallback) stays the default. Marwane's `RecordedSpeech` stays, wrapped only when asked: `create_speech_backend(..., recorded=True)`. `RecordedSpeech` gains `prefetch` (only the sentences without a clip go to the synthetic voice's cache), a combined label, and a fix: a voice made while slow speech is on now knows the normal pace. | Trap 4: Edge is Zakaria's default. The clips are an adult male voice, Edge's English voice is a kid's: mixing them by default would change Willy's voice from one line to the next. |
| `tests/test_flexion.py` | Both sides' tests kept. In `test_a_hidden_side_or_elbow_is_asked_for` Marwane's assertion `status == "MESURES PARTIELLES"` is dropped (comment in the test). | Zakaria's rule: without the hip the lean is "not measured", not "missing", so the status is SUIVI ACTIF. |

## The twelve traps

1. **Rep counting vs progressive ROM.** Marwane's filter needs a peak 40% of the way to the target
   (51 degrees): with progressive mode (rest 14 / rise 19) it threw away a stiff shoulder's 30 degree
   reps (3 of Zakaria's tests failed at the raw merge). Now, in progressive mode only, a gesture of at
   least 1 s counts when it **holds steady at its own maximum** (Zakaria's hold detection) or rises
   `PROGRESSIVE_MIN_EXCURSION_DEG` (10) above the rising threshold. Flicks and small waves are still
   ignored in both modes; normal mode is unchanged. Proved by 4 new state-machine tests plus Zakaria's
   progressive tests.
2. **Two hip fixes.** Zakaria's kept, Marwane's stand-in hip removed (see above).
3. **Side calibration.** Jitter tolerance + optional hip combined; the lean `None` is safe. New test:
   jitter and a stray frame without the hip, a 25 degree lean not judged, a real swing still refused.
4. **Voice.** Edge default unchanged (`audio.backend: edge`). New `audio.recorded_voice: false`
   (validated as a bool). When true: exact-match English clip first, then the configured voice (Edge,
   which falls back to Piper/Windows by itself). French is never wrapped. `set_speed`,
   `say(text, cancel, on_start)` with the lip-sync envelope, `close` and `prefetch` all keep working.
5. **Clips vs reworded lines.** Zakaria's wording wins: 12 clips no longer play (list below).
   `test_the_fixed_english_lines_of_the_every_visit_sections_are_recorded` was changed on purpose:
   its allowed "not recorded yet" set (`NOT_RECORDED_YET`) now names Zakaria's reworded and new lines.
6. **Silhouette default.** `makehuman-male` everywhere (module default, profile, physio form), with
   `body_dir` comparing against `"classic"`. This *is* Zakaria's rule ("unconfigured means man": his
   `--skip-home`, tour-skip and demo paths all pick `makehuman-male`); Zakaria's `"classic"` default
   was the untouched base value and made the web interface show the old body before a patient is
   chosen. Zakaria's sex-based choice and Man/Woman toggle stay; "classic" stays selectable.
7. **Extension guard.** Marwane's "extension only below the horizontal" is in Zakaria's
   `_process_side`. New test: overhead flexion with the hip hidden (vertical reference) is not clamped,
   an arm behind the body below the horizontal still reads 0.
8. **Physio upper target.** Marwane's report of a peak above `target_max_deg` applies in normal mode;
   progressive mode skips it on purpose (no fixed target). New test shows both.
9. **Licences.** `src/ui` listed as the team's own code, with Lucide 0.469.0 (ISC) and Chart.js 4.4.7
   (MIT) loaded from the jsDelivr CDN. Fixes Zakaria's failing licence test. Marwane's B7 row for the
   recorded clips is kept.
10. **Logging in the web flow.** `app_log.setup()` runs before the web/legacy branch and Uvicorn's
    logging config keeps existing loggers. New test: a web-flow session writes `mouvement.reps`,
    `mouvement.profil` and `mouvement.calibration` lines to the journal file after Uvicorn configured
    its logging.
11. **Undeclared packages.** `starlette` and `uvicorn` added to `requirements.txt` (bold in the
    licences). I also declared `websockets`: Uvicorn needs it for `/ws/state` and `app.js` has no
    polling fallback. All three were already pinned in `constraints-windows-py313.txt`, so nothing new
    gets installed. Drop the `websockets` line if you prefer the strict reading.
12. **Shared settings.** Zakaria's stay (edge, complete guidance, announce every rep, visibility 0.45).
    Marwane's tuning was at 0.60. One of his tests was changed on purpose: with 0.45 the far side at 0.5
    counts as seen. The test now hides the far side too, and also checks that nothing gets measured.

## Kept, changed, dropped

**Zakaria:** everything kept. Behaviour changes that come from Marwane's fixes: flicks under 1 s and
small unheld waves no longer count as reps in progressive mode either. The silhouette shown before a
patient is chosen is `makehuman-male` instead of "classic". `requirements.txt` declares
starlette/uvicorn/websockets.

**Marwane, kept:** side calibration jitter tolerance and its journal lines; extension-guard fix;
upper-target report; `make_gentle`; caches (Willy shadow, home background, dashboard shade layer,
render-key rounding); side diagnostic line and journal lines (adapted); PersonLock following the near
side (legacy app and validation recorder); end-of-run totals fallback; profile temp-file cleanup;
`test_licences` .env fix; `docs/sprint-status.md` notes; README line (updated for Edge); the 240 clips,
manifest and `RecordedSpeech`; the gesture filter (adapted).
**Marwane, changed:** clips are opt-in, not the English default; `RecordedSpeech` gains prefetch and
the slow-pace fix; the gesture filter has a progressive rule.
**Marwane, dropped:** the stand-in hip (Zakaria's mechanism replaces it). Also "tronc missing /
MESURES PARTIELLES / INDETERMINE" for standing side-on without the hip: Zakaria's "not measured"
replaces it. The physio still sees it as blank in the journal and named in the diagnostic line.

## Results

- `python -m ruff check .`: `All checks passed!`
- `python -m pytest -q -p no:cacheprovider` (with `MOUVEMENT_DATA_DIR` and `MOUVEMENT_EXPORT_DIR` set to a scratch folder): `502 passed in 255.39s (0:04:15)`
- Before the fixes (raw merge, same command): `7 failed, 480 passed in 345.59s`. The failures were
  traps 1 (3 tests), 5, 9, 12 and the deliberate lean change.
- Smoke: `python -c "import app_live_cv, src.app_backend, src.web_server, src.desktop_app"` imports ok.

**Tests added (15):** `test_state_machine.py`: 4 (progressive stiff shoulder counts, unheld attempt
counts, flicks/waves ignored in progressive, flick/wave ignored in normal). `test_recorded_voice.py`: 7
(off by default, opt-in English only, no synthetic voice, slow pace at creation, prefetch forwarding,
coach wiring, setting validation). `test_flexion.py`: 2 (calibration jitter without the hip, overhead
flexion in the vertical reference). `test_rules_engine.py`: 1 (upper target in progressive mode).
`test_new_pipeline.py`: 1 (web-flow journal lines).
Rep counting in both modes, side view without a hip (Zakaria's and Marwane's tests, adapted) and voice
selection are covered.

**Tests changed on purpose (4 assertions, each with a comment):** the lean "not measured" in
`test_standing_side_on_with_the_hip_hidden_...` and in `test_a_hidden_side_or_elbow_is_asked_for`; the
visibility 0.45 in `test_nothing_is_tracked_when_the_shoulder_is_hidden_too`; `NOT_RECORDED_YET` in
`test_the_fixed_english_lines_of_the_every_visit_sections_are_recorded`. No test was deleted.

## Known issues and risks

1. **The web flow follows nobody in particular.** `RehabController` never sets `detector.choose`, so
   with `num_poses: 2` it takes MediaPipe's first person. Someone walking behind can be tracked instead
   of the patient. Neither branch wires PersonLock there, and adding it would change Zakaria's flow, so
   it is a question, not a fix.
2. Progressive mode counts any steady hold above the rising threshold (Zakaria's design). Scratching or
   adjusting the camera with a still arm can count. `PROGRESSIVE_MIN_EXCURSION_DEG` (10) is a
   placeholder.
3. Without the hip, the lean is not measured and leaning back inflates the flexion angle (vertical
   reference; a 25 degree lean reads a resting arm as about 33 degrees). The patient must sit upright.
4. A hip that flickers during side-on calibration mixes hip and proxy trunk lengths. Calibration
   restarts (CAL_MOVED) are possible; Marwane's jitter tolerance absorbs only part of it. Needs a
   real-camera check.
5. The web interface loads Lucide and Chart.js from a CDN: offline, its icons and charts are missing.
   The Edge voice also needs the internet (it falls back to Piper/Windows).
6. `edge-tts`, `miniaudio` and `pywebview` are in `requirements.txt` but not pinned in
   `constraints-windows-py313.txt` (left as is).
7. The recorded clips are test files (licences B7), an adult male voice next to Edge's kid voice, and
   template clips only match the one value they say.

## Clips to re-record (Zakaria's wording)

No longer match their line (12): `E3.01`, `E3.01-both`, `E3.13`, `E3.14`, `E4.02`, `E4.02-both`,
`E4.03`, `E4.04`, `E4.05`, `E4.06`, `E5.04` (template), `E6.04`. The old WAVs stay in
`assets/willy/voices/en` (unused).
Fixed lines or variants with no clip: `S3.11` (new sex question), `E3.01-forward`, `E3.15`,
`E3.15-both`, `E3.15-forward`, `E3.16`, `E6.16`, `E6.16-forward`, `E9.07-both`, `E9.10-both`, plus
Marwane's unrecorded `E6.07`, `E6.14`, `E6.15`.

## Questions

**For Zakaria**
- Should the web flow use PersonLock like the legacy app, since `num_poses: 2` promises to keep
  following the patient?
- Is "hold at the max, or 10 degrees above the rising threshold, for at least 1 s" the right minimum
  for a progressive rep (to confirm with the physio)?
- Is the "classic" silhouette still wanted at all (it is a licence blocker, B5)?
- Should Lucide and Chart.js be bundled for offline use? Should edge-tts/miniaudio/pywebview be pinned
  in the constraints file?

**For Marwane**
- Is it fine that standing side-on without the hip now gives a CORRECT rep with the lean "not
  measured", instead of MESURES PARTIELLES?
- Re-record the 12 clips with Zakaria's wording and the new lines, or keep the clips opt-in only?
- Please re-test side-on calibration on the real camera (your 19 Dec journal): Zakaria's mechanism
  with your jitter tolerance.

**For both**
- `min_landmark_visibility` 0.45 (Zakaria) or 0.60 (Marwane's tuning)?
- Keep `websockets` declared in `requirements.txt`?
