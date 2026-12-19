# Sprint status (improvement sprint, from 25 Nov 2026)

Live record of the sprint run from the "Mouvement + Willy: improvement sprint prompt" doc.
Updated after every phase.

## Choices made at the start

- Optional parts: **new silhouette body (Phase 11)** only. Not built: offline voice
  commands (5.2), Darija text (10.4), Windows installer (8.2).
- Second exercise: **both arms sideways** (same front camera).
- Asked on 2 Dec ("do phase 10 but without darija"): the rest of Phase 10, so the other 10.1
  option, **arm forward (shoulder flexion) with the camera beside the patient**, as a third
  exercise. Darija (10.4) stays out.
- Physio settings: **default PIN 0000**, changeable in settings.
- 18 Dec 2026: Marwane approved a Phase 11 body: **`makehuman-male` (CC0 1.0) is now the default**
  silhouette; the classic body stays selectable until its frames are deleted (B5 in licences.md).
  His other changes of that day (gentle reps after "J'ai mal", overhead flexion clamp, caches) are in
  their own commit. One of them was not kept: counting a peak up to `overshoot_warn_deg` (110) as
  inside the target. `target_max_deg` is the physio's limit, so a rep above it is still reported.

## Progress

| Phase | Status | Notes |
| --- | --- | --- |
| 0 Setup and baseline | done | see below |
| 1 Foundations | done | cue codes, layout module, App class, exercises in YAML |
| 2 Plan per patient | done | plan in profile, physio settings (PIN 0000), resting angle, sets |
| 3 Results and history | done | session files, results screen, 30-day history, export PDF/CSV/JSON |
| 4 Safety | done | pain check, J'ai mal, stop rules, seated mode, risk analysis |
| 5 Hands-free, camera | done | gesture, person lock, camera reconnect, fast start, face check (5.2 not chosen) |
| 6 Speed | done | camera thread, --debug timings, cached drawing, automatic fast model, hand model off |
| 7 Validation tools | done | protocol EN/FR with consent form, recorder, report, rotation chart |
| 8 Ready to share | done | licences with 6 blockers and their options, journal and error screen; 8.2 not chosen |
| 9 Willy polish | done | mouth follows the voice, points and looks at each zone, idle variety, pronunciation pass, express tour, chattiness |
| 10 More for patients | done | both arms sideways, arm forward with the camera at the side (2 Dec), accessibility page, week dots and badges; 10.4 not chosen |
| 11 New silhouette body | done, waiting for approval | half-body framing (Marwane, 27 Nov); CC0 MakeHuman bodies (woman, man) in the physio settings, the current body stays the default; before/after sheet sent |
| After the sprint (13 Dec) | done | 3D coach and patient figure removed (Marwane); full-screen camera with Willy, the guidance and the count; side silhouette for the arm forward |

## Desktop folder

- `C:\Users\hp\Desktop\marwanes app` matched commit `ce68d90` exactly on 25 Nov (no local edits).
- Installed there: `pose_landmarker_full.task`, `pose_landmarker_lite.task`, `hand_landmarker.task`,
  `fr_FR-tom-medium` and `en_US-ryan-medium`. Python 3.13 on Windows (see `constraints-windows-py313.txt`).
- No shell on the PC this run, so files are synced by copying.
- Last synced: the side silhouette for the arm forward, 13 Dec (the commit that adds this line); updated after each phase.

## Baseline (before)

Measured in the build workspace (Linux, 2 cores) with `python tools/benchmark.py`, before any change.
Marwane's PC numbers will differ; run the same command there to compare.

| Measurement | Median (ms) | 95th percentile (ms) |
| --- | ---: | ---: |
| Exercise screen, 1280x840 | 7.0 | 23.3 |
| Exercise screen, 1920x1080 | 7.1 | 21.2 |
| Home screen, 1280x840 | 6.4 | 36.1 |
| Analysis of one frame | 0.1 | 0.1 |

- Tests: 231 passed, 19 skipped with the models installed; 227 passed, 23 skipped without them (0 failed either way).
- `main()` in `app_live_cv.py`: 220 lines.

## After Phase 6 (same workspace, same command)

| Measurement | Before: median / p95 (ms) | After: median / p95 (ms) |
| --- | ---: | ---: |
| Exercise screen, 1280x840 | 7.0 / 23.3 | 3.5 / 14.6 |
| Exercise screen, 1920x1080 | 7.1 / 21.2 | 4.2 / 14.7 |
| Home screen, 1280x840 | 6.4 / 36.1 | 4.2 / 23.2 |
| Analysis of one frame | 0.1 / 0.1 | 0.1 / 0.1 |

The 95th percentiles move a lot between runs here (shared 2-core workspace); the medians are the
stable numbers. On top of drawing, the pose model now runs in its own thread, so the screen no
longer waits for it. Run `python tools/benchmark.py` and `python app_live_cv.py --debug` on the PC.

- Hand model (`hand_landmarker.task`, 1280x720 frame): 11.7 ms per frame here. It only drew palms
  and fingers on the avatars, so it is now off by default: 11.7 ms saved on every tracked frame.
- Tests: 358 passed, 19 skipped after Phase 8 (from 231 at the start of the sprint).

## Decisions

- Phase 0.1: the voice test assumed 22.05 kHz; Tom's voice is 44.1 kHz, so the test now reads the
  voice's own sample rate.
- Phase 0.3: CI already existed (Windows only). It now also runs on Linux, lints with ruff and
  downloads the current voices (Tom, Ryan) instead of the old Siwis voice. `gh` isn't logged in
  here, so check the Actions tab on GitHub for the result.
- Validation tools: `record_clip.py` and `evaluate_dataset.py` already exist at the repo root, so
  Phase 7 extends them instead of writing new ones in `tools/`.
- Phase 1.1: the first-session tour said "And now, lower slowly" (S7.12) as soon as the arm reached
  the zone, because the hold cue also contained "redescendez"; S7.11 ("Hold it") now plays first.
- Phase 1.2: renders of 35 screen states were compared before and after the layout change with a
  frozen clock: identical.
- Phase 1.3: the end-to-end tests now patch `src.desktop_app` (where the app lives) instead of
  `app_live_cv`.
- Phase 2.2: the PIN is 0000 until the physio changes it (chosen at the start of the sprint);
  the settings button shows on Willy's home once the tour is done, so the tour stays simple.
- Phase 2.3: calibration now accepts a resting arm up to the target minimum - 15 deg (65 deg by
  default) so a stiff shoulder can calibrate; an arm raised higher is still refused.
- Phase 2.4: a gentle session (pain 4-6, Phase 4) will have 30% fewer reps per set.
- Phase 3.4: no folder dialog (it could freeze the OpenCV window, which can't be checked here); the
  export goes to Documents\Mouvement with an "Open the folder" button. The PDF is a new multi-session
  report; `src/report_generator.py` still makes the one-session report of the web version.
- Phase 4.2: "J'ai mal" takes the place of "Mesures" during a session (Mesures stays on key D and
  before/after the session), so the patient always finds it in the bottom bar.
- Phase 4.4: seated mode estimates the trunk lean from the shoulder line's tilt, minus 5 deg of
  natural tilt as the arm rises; this is only used when the plan says seated.
- Phase 4.5: the risk analysis is in French, like the README; it names the tests of later phases,
  and a test checks that every named test exists once its phase lands.
- Phase 5.1: gestures only on the session screen (pause while counting; resume after a pause made from
  a distance), so the camera model never runs on Willy's home or after a pause clicked at the PC, as
  before. Not on the tour or results screens.
- Phase 5.3: the lock re-finds the patient only by position (never switches to someone else after a
  delay); a new session, an arm change or C restarts it.
- Phase 5.4: no camera probing at first use (DirectShow is slow to open cameras); the camera number
  is set in the physio settings.
- Phase 5.5: loading stays on the main thread (Panda3D, the OpenCV window and the Windows DLL order
  need it); the window is refreshed between steps instead.
- Phase 5.6: the face check fires from about 24 deg with depth, 32 deg without.
- Phase 6.1: `--debug` shows each stage's time at the top of the screen and writes
  `%APPDATA%\Mouvement\timings.csv`; garbage collection was checked and is not what slows the slow
  frames here (the shared CPU is).
- Phase 6.2: the camera and the pose model run in a worker thread; the screen takes the newest
  result. `performance.pose_thread: false` brings back the single loop if anything misbehaves.
- Phase 6.3: the fixed parts of the session screen are drawn once and reused; Willy's renders are
  kept up to 48 MB.
- Phase 6.4: after 3 s of tracking below 15 images/s with the full model, the app switches to lite
  and saves it in the profile; the physio can choose Automatic / Accurate / Fast in the settings, and
  `--model` always wins. The default download now includes the lite model (5.5 MB, same licence).
- Phase 6.5: the hand model is off unless `--hands` or `performance.hand_model: true`.
- Settings page: long values now shrink to fit their box ("Au choix du patient" used to run under
  the minus button).
- Phase 7: the two earlier root tools became subcommands: `record_clip.py angles` (new) and
  `record_clip.py quality` (the labelled clips), `evaluate_dataset.py angles` and `quality`.
- Phase 7.2: study files go to `%APPDATA%\Mouvement\validation`, next to the patient data and out
  of the code folder. A stopped session resumes at the first missing trial; `--shuffle` mixes the
  positions of each round; `--blind` hides the app's angle from whoever reads the goniometer
  (added because the protocol asks for it).
- Phase 7.3: Bland-Altman limits use the correction for several trials per volunteer (Bland &
  Altman 2007); confidence intervals resample volunteers. The ICC code gives Shrout & Fleiss's
  published 0.29 on their example. numpy and matplotlib only (no new library).
- Phase 7.4: in the synthetic model, the 24 deg (depth) and 32 deg (width) thresholds keep the
  rotation error the app accepts within about 2 deg; at 45 deg it would reach 9 deg.
- Phase 7.1: the protocol's ethics section names law 28-13 (biomedical research, ethics committee;
  decree of 4 May 2026, AMMPS) and law 09-08 (CNDP) as questions for the supervisor, not advice.
- Phase 8.1: licences checked at the source on 27 Nov (PyPI metadata of the pinned versions,
  model cards, project pages). Blockers: piper-tts GPL-3.0-or-later (embeds espeak-ng); the Tom
  voice comes from an AGPL-3.0 model whose author adds conditions (never name the author in the
  app, never present the voice as a real person); the Ryan voice's dataset is CC BY-NC-SA 4.0;
  the GLB avatars and Male-low.OBJ (source of the silhouette frames) have no licence; Segoe UI is
  loaded from Windows, never bundled. Mouvement's own code has no licence yet: a team decision.
- Phase 8.3: the journal wraps the console instead of rewriting every print, so nothing printed is
  lost (with the double-click launcher there is no console at all). The camera thread's errors now
  reach the screen loop. English button labels were measured in French, so they sat off-centre:
  fixed for every button.
- Marwane, 27 Nov: the abduction silhouette doesn't need the whole body; cut it from the hands'
  reach (pelvis) to the head so the patient can stand closer. Done before Phase 8: the silhouette
  stops at the fingertips of the hanging arm (soft edge) and fills the picture from there to the
  head, so the shoulders are 0.37 of the picture's height instead of 0.28 (the patient stands about
  a quarter closer: roughly 1.4 m instead of 1.8 m from a usual webcam). Not cut higher, at the
  pelvis: the hips would sit at the bottom edge, and without them the app measures against the
  shoulder line, a rougher angle. "Step back" now comes from 1.15x the ideal size (was 1.28x) and the
  camera-height advice from 0.3 shoulder width (was 0.4), so the hips stay in view. On a 4:3 camera
  the silhouette moves away from the raised arm so the hand stays in the picture. Willy's lines
  S4.02 and S4.04 now say "upper body" and "hips".
- New Willy lines: E3.10 (gesture recognised); E6.08 reworded (the app now retries).
- New Willy lines: E9.01, E9.03 to E9.12 (pain and safety).
- New Willy lines: E6.09, E6.10, E6.11 (sets), E8.01 (plan updated), E7.04 to E7.07 (history trend),
  E8.02 (export saved); in lines.yaml, and added to the script doc at the end of the sprint.
- Phase 9.1: Willy's mouth follows the loudness of his voice (every 40 ms: closed, half open, open);
  with the Windows voice, which gives no sound to measure, it follows the rhythm of the text instead.
- Phase 9.5: "Willy parle : beaucoup / normalement / peu" is the last row of the physio settings.
  "Normalement" is the app as before. "Peu" doubles the pauses between lines, counts every 10
  movements and drops the everyday lines (encouragements, "still there?", tips, button reminders);
  "beaucoup" shortens the pauses and counts every 3. Safety and pain lines, and the lines needed to
  go on (framing, camera, sets, start and end), play at every level.
- Phase 10.3: the week's dots count days with a session since Monday (a second session on the same
  day doesn't fill a second dot), against the plan's sessions per week capped at 7. The profile keeps
  a running total of movements (the 100 badge) and the earned badges with their date, so a badge
  never disappears when old days leave the profile's 60-day list. A badge earned when the app closes
  mid-session is celebrated at the end of the next one. "Willy parle : peu" keeps the badge lines:
  they are rare and only celebrate.
- Phase 10.2: the settings got a second page ("Écran et voix") rather than smaller rows, so large
  text stays readable there too. Large text scales every font in the shared painter; the few places
  that would overflow were fixed (the big count and the wordmark keep their size, the help tips
  shrink to fit and "Revoir la visite" moved beside the help title, values shrink back to the normal
  minimum, the pain scale's right label is right-aligned). High contrast is not a second palette:
  the painter measures the colour behind each text and darkens (or lightens) the text until it
  reaches 7:1, so every screen, present and future, is covered; the worst text is 4.7:1 (white on
  the pain scale's red). Found on the way: the normal theme's grey text is 4.45:1 on the white
  background, just under AA (4.5:1), and the last help tip overlapped "Revoir la visite" (fixed).
  The colours of the normal theme are unchanged: that is Marwane's design choice.
- Phase 10.1 (both arms sideways, chosen in Phase 0): the counted angle is the lower arm's, so
  "both reach the target band" and the hold time come out of the existing state machine unchanged;
  each arm is smoothed on its own first. The other checks take the worse side (the more bent elbow,
  the higher shoulder, the larger drift). Calibration checks that the higher-resting arm is down.
  The gap between the arms is a live warning (E4.12) and, above 15 deg during the movement, a
  correction after it (E5.21). A both-arm processor has arm "both": logs, the state machine, the
  silhouette, Willy, the coach and the skeleton all read it; one-arm sessions are unchanged (all the
  old tests pass untouched). Profiles are now schema 3: one plan per exercise (a version 2 plan
  becomes the abduction plan); the physio picks the exercise in the settings' first row. Lines that
  speak of one arm got a `both:` wording (27, checked by the pronunciation pass), not a template
  field, so each sentence reads naturally in both languages. The 10.1 alternative "arm forward"
  was added on 2 Dec (next entry).
- Phase 10.1, arm forward (flexion), camera beside the patient (`config/exercises/flexion.yaml`,
  short name "Bras devant"): the angle is the 2D angle between the trunk line (shoulder to hip) and
  the upper arm, on the side nearest the camera, which is the plane of the movement; an arm behind
  the body (opposite the nose) reads 0, so an extension never counts. Side-on means the two
  shoulders are closer than 0.45 trunk lengths in the image (facing the camera it is about 0.75);
  the side nearest the camera is told by MediaPipe's estimated depth when the two shoulders differ
  by more than 0.05, else by visibility (the far side is partly hidden). Facing the camera gives
  "Tournez-vous de côté" (E3.11), the other arm toward the camera "Faites demi-tour" (E3.12), a
  missing shoulder, elbow or hip E3.13. Calibration uses the side seen; the shrug scale is 0.75 x the
  trunk length (the usual shoulder-width-to-trunk ratio, so the 12 % threshold keeps its meaning).
  Drift out of the plane cannot be seen side-on: it is not measured and not counted as a missing
  measure (`state_machine.unmeasured`; blank in the logs and the export). No silhouette side-on (it
  is drawn facing the camera): the tour checks the side seen instead (S4.12, then the E3.11-13
  advice) and skips the silhouette button. (Since 13 December there is one: see below.) Willy got 27 side-on layers rendered with the sprite
  tool (headless Chrome worked), with his own anchor points for the demo's circles; the 3D coach
  and the patient's figure turn a quarter and raise the arm forward (side-on the figure shows the
  measured angle: two overlapping shoulders cannot be retargeted). 15 lines got a `forward:`
  wording; the pronunciation pass now reads every variant. The other two exercises are unchanged
  (all their tests pass untouched, apart from one settings test that now steps back instead of
  forward to return to one arm, since three exercises go round).
- Phase 9.2: Willy points from the shoulder on the zone's side at the angle of the line to the
  zone's centre (0 down, 90 level, 160 at most, 30 at least so a point downward is still seen);
  more faithful than a fixed "higher zone, higher arm" scale, and the same rule works for the big
  Willy of the demo. He turns his head (18 new layers, the same model turned 20 degrees) when the
  zone is more than half a head to one side. A point with no zone now lasts the line (4 s, or as
  long as he speaks) instead of staying up until the next line. The old "wave every 7 s before the
  session" became one greeting wave, then the idle moves; a glance alternates with a stretch or a
  wave, so the two bigger moves come every 30-60 s. Nothing idles while he talks, points, acts or
  the patient exercises.
- Phase 9.3: the pass read 392 texts (every line, every {a / b} option and singular form, and the
  screen cues the French voice may read). The French voice read 3 words the English way: "Willy"
  (wˈɪli, now "Houili": the silent h stops "Je suis‿z‿Ouili"), "express" and "coach". No symbols,
  abbreviations or sounds missing from the voices; the numbers read right (1,5 is "un virgule
  cinq"). Units after a number (°, %, m, cm, s, min) are respelled in both languages for future
  lines. The CI renders every line on Linux; a manual run ("Run workflow") keeps all_fr.wav and
  all_en.wav for a week (not on every push: 190 MB).
- Phase 9.4: the express tour also asks which arm (otherwise the first movements could be on the
  wrong side), so it is safety, arm, camera and the first movements. It is the highlighted button;
  the full tour is the other button and stays in Help. The dots under the bubble count the tour's
  stages (4 or 6), not each line, so they move at a pace the patient can follow. Back is only in the
  screen tour, the one part that is a sequence of things to look at; elsewhere a step is a choice.
- `src/synthetic_pose.py`: one synthetic-body helper for tests, previews and tools (both arms,
  turning, seated, free hand raised).
- Phase 11 body: MakeHuman's base mesh with its default sliders for a 25-year-old (average muscle,
  weight, height and proportions; the three ethnic mixes equal), a woman and a man. CC0 checked in
  four places (MakeHuman's LICENSE.md and LICENSE.ASSETS.md, the header of every file used, its
  licence page and its 2020 FAQ). The nipples are flattened with two MakeHuman targets; no clothes.
  Only MakeHuman's data files are read: its code is AGPL and is not used.
- Phase 11 shoulder: MakeHuman's default skeleton gives the joints (shoulder, sternoclavicular, hips)
  and its skin weights move the arm and the shoulder girdle. With the rig's weights as they are, the
  top of the shoulder dented past 120 deg, so near the joint they are solved again as the smoothest
  field over the surface (within 0.75 shoulder half-widths for the arm, 1.2 for the girdle): the
  deltoid turns with the arm and the collarbone rises with the shoulder blade, without a crease.
  The rest pose bends the elbows 47 deg with the forearms forward; they are opened to a soft 15 deg.
- Phase 11 steps: every 5 deg like the current frames (0, 10 ... 160 are all there), not every
  10 deg: the app cross-fades neighbouring frames, and 10 deg apart the arm shows double during
  the fade. 33 frames per body, 1.7-2 MB each.
- Phase 11 framing: each body's proportions (head, hands' reach, hips, raised hand, other arm) are
  measured on its posed mesh and stored in its `silhouette.json`; `src/silhouette.py` frames with
  them, and the current body (no proportions in its file) keeps the old constants. The new bodies
  have narrower shoulders for their height, as most people do, so they are drawn a little smaller
  and the patient stands about 13 % (man) or 20 % (woman) further back. The loader is otherwise
  unchanged. Setting: "Corps de la silhouette" on the "Écran et voix" page (Actuelle, the default;
  Nouvelle, femme; Nouvelle, homme). Once one is approved: set `DEFAULT_BODY` in
  `src/silhouette.py`, delete the old frames, and licence blocker B5 is closed.
- Found while building Phase 11: with large text, "Normalement" ran under the − button of the settings
  (when no one-line size fitted, the two-line fallback drew a lone long word larger than the
  smallest size tried). The fallback now never exceeds that size and shrinks such a word to its box.
- Found at the finish: CI on Linux had been red since 23 Nov. MediaPipe imports `sounddevice`, which
  starts PortAudio as it is imported; the Linux runner has PortAudio but no sound server, so the
  start-up error stopped every import (Windows was green). `src/__init__.py` now marks the module
  missing when PortAudio cannot start: MediaPipe skips its audio part (unused) and Willy's voice
  reports itself unavailable, so a PC with broken sound still opens the app, with his bubble only.
- The Linux runner then also missed `libGLESv2.so.2`, which MediaPipe's pose model needs there: the
  workflow installs `libgles2` with the other system libraries.
- 13 Dec, Marwane: "delete this 2 models as they have no use" (the 3D coach and the patient's 3D
  figure). Removed completely: the avatar view, its buttons (Homme / Femme, Voir les avatars), the
  coach choice in the tour (S3.06) and the screen tour's coach lines (S5.04-S5.07), Panda3D, and
  the hand model, which only drew palms and fingers on the figures. S5.02 and S6.14 no longer name
  the coach. The silhouette's demo cycle moved into `src/silhouette.py`. The figures' tests went with
  them (nothing they checked remains); the app test that checks pausing stops the pose model keeps
  that check. Old profiles keep loading (the coach choice is ignored), and `--no-avatars`,
  `--hands` and `--no-hands` are still accepted and do nothing. Licence blocker B4 is closed.
- 13 Dec, Marwane: the camera can go full screen "to better see myself", with Willy in the bottom-left
  corner, the messages and the count. The "Plein écran" button takes the old view button's place
  (keys F and V; Échap leaves it, a second Échap closes as before). The view has its own canvas,
  840 units tall and as wide as the window's shape, so nothing is letterboxed in a 16:9 window;
  the picture is fitted, never cropped (a raised arm must not leave it). Willy bottom-left facing
  the picture, his bubble above the guidance (which sits between him and the buttons and grows
  upward), the count top-right with the hold bar, and the session's buttons stacked bottom-right:
  the main one, Terminer and J'ai mal during a session (safety first), and Écran normal. A line of
  Willy's that points at the main, Terminer or J'ai mal button rings that button here. The window
  itself goes full screen and comes back. The tour, the help and the results keep the normal
  screen (their spotlights and panels are laid out for it); the end of a session leaves the full
  screen. Panels are dark and 76 % opaque, so white text stays above 7:1 even over a white wall;
  the accessibility tests draw the new view too (large text, high contrast, English).
- 13 Dec, Marwane: "when i tried the other 2 movements there is no silhouette". Both arms already had
  one (off at each start, like the others: button or G). The arm forward now has a side silhouette:
  `render_frames.py --side` poses each body (classic, MakeHuman woman and man) with the working
  arm hanging relaxed, then rising forward about the shoulder's lateral axis with the same girdle
  rhythm, and turns it a quarter so that arm is nearest the camera (33 frames, 0-160 deg, in a
  `side/` folder per body). The app turns it to face the way the patient faces (right arm and the
  mirror view: the screen's left) and places it by the trunk, shoulder to hip, the length a side-on
  patient shows the camera; the half body fills the height as from the front, and the body and the
  raised arm are centred together, so the patient stands a little behind the middle. Its check
  (`side_alignment`) takes the side-on checks first (`side_check`: side-on, the working arm nearest
  the camera, shoulder, elbow and hip seen), then the place, with advice for someone side-on: a
  step toward or away from the camera is a step to their side, and moving across the picture is a
  step forward or back (Willy's `forward:` wordings of S4.04-S4.07). The tour now shows it after
  S4.12 (which lost "I'll say when I see your side") and points at its button (S4.10) side-on too;
  `side_placement` is replaced by `side_alignment`. Same bodies and licences as the front frames.

## To test on the PC

- After the side silhouette (13 Dec): Réglages kiné (0000) → Exercice: "Bras devant", save. Put the
  camera beside you at shoulder height, stand side-on with the chosen arm toward it, and press
  "Silhouette" (or G). The blue body should be in profile, facing the way you face, and raise its
  arm in front of it. Step into it: the outline turns green when you match it, and orange with
  advice otherwise (try a step toward the camera, and a step forward). Try the left arm too (the
  silhouette faces the other way), and the "Nouvelle, femme / homme" bodies. Then "Deux bras": the
  silhouette (G) raises both arms.
- After the full-screen camera (13 Dec): on the session screen, press "Plein écran" (or F). The
  camera should fill the screen, with Willy in the bottom-left corner, the message beside him, the
  count in the top-right corner, and Commencer (then Faire une pause, Terminer, J'ai mal) and Écran
  normal in the bottom-right corner. Do a few movements: Willy moves with you and the count goes
  up. Press Échap: back to the normal screen (a second Échap closes the app). Check that the help
  (H) shows the normal screen, and that Terminer leaves the full screen. The 3D figures are gone.
- After the arm-forward exercise (2 Dec): Réglages kiné (0000) → Exercice: "Bras devant", save.
  Put the camera beside you at shoulder height, about 2 m away, and stand side-on with the chosen
  arm toward the camera. Check that facing the camera makes Willy say "Tournez-vous de côté", that
  turning the other way makes him say "Faites demi-tour", that a raise in front of you is counted
  and its angle looks right (90 deg = arm level), and that leaning back gives "Gardez le tronc
  droit". Swinging the arm behind you must count nothing. Look at Willy: side-on, raising the arm
  forward. Then go back to "Un bras": everything as before.
- After Phase 11: Réglages kiné (0000) → "Écran et voix" → "Corps de la silhouette": choose
  "Nouvelle, femme", save, and show the silhouette (G). Check that the head
  sits near the top and the hands just above the bottom, that the outline turns green when your
  shoulders match, and that the arm and shoulder move smoothly. Then try "Nouvelle, homme", the
  both-arms exercise, and "Actuelle". Tell me which body should become the default.
- After Phase 9: run the app with sound. Listen to Willy: his mouth should
  open and close with his voice, and in French he should say "Willy", "visite express" and
  "coach" the French way. To hear every line: `python tools/render_voices.py`, then play
  `output\voices\all_fr.wav` (the times of each line are in `all_fr.txt`); tell me any word he
  says wrong and I'll add it to `assets/willy/pronounce.yaml`. Replay the tour from Aide: the
  dots move under the bubble, Retour works in the screen tour, and Willy points at each zone.
  Leave the home screen alone for two minutes: he blinks, glances, stretches or waves. Try
  "Willy parle : peu" in the physio settings during a short session.
- After Phase 8: start the app once from the double-click launcher, then open
  `%APPDATA%\Mouvement\logs\mouvement.log`: it should start with the version, Python and
  Windows lines. Read `docs/licences.md` with Zakaria and decide B1-B5 (and a licence for
  Mouvement's own code) before sharing the app outside the student demo.
- Half-body silhouette: open the camera view with the silhouette (G), stand where your upper body
  fits it (outline green), and check that raising the arm to 90 deg keeps the hand in the picture
  and that the app shows "Suivi actif" (not "Cadrage serré") when you stand a little too close.
- After Phase 7: a dry run of the study with a teammate, before the real afternoon:
  `python record_clip.py angles --subject TEST --arms right --trials 1 --blind`, then
  `python evaluate_dataset.py angles`, and open `%APPDATA%\Mouvement\validation\report`.
  Check the camera distance (section 2.2 of the protocol) and that the window keys respond.
  Give the consent form (appendix A of the protocol) to the supervisor to review, with the ethics
  questions of section 7.
- After Phase 6: run `python app_live_cv.py --debug`, do a short session and note the stage times
  shown at the top (and `python tools/benchmark.py`); add them here. Open the physio settings:
  "Modèle de suivi" says "Automatique", or "Auto (rapide)" if the PC was too slow for the full
  model. If the screen freezes or stutters, set `performance: pose_thread: false` in
  `config/exercise_config.yaml` and tell me what happened.
- After Phase 5: during a session, hold your free hand above your head for 2 s (pause), then again
  (resume); ask someone to walk behind you; unplug the camera for a few seconds and plug it back;
  turn your body about 30 deg and check Willy asks you to face the camera. Note the startup times
  printed in the console ("[DÉMARRAGE] Fenêtre en … s, prêt en … s") and add them here.
- After Phase 5: check that "face the camera" never shows when you stand straight (MediaPipe's depth
  is noisy; the thresholds are in config/exercise_config.yaml, filtering:).
- After Phase 4: start a session and answer the pain question (try 2, 5 and 8 on three days); during a
  session press "J'ai mal" (or P); try the seated mode from the physio settings.
- After Phase 3: finish a session, press "Mon bilan", then "Historique", choose a period and
  "Exporter"; open `Documents\Mouvement\bilan_...\bilan.pdf` and `mouvements.csv` in Excel.
- After Phase 2: on Willy's home, press "Réglages kiné", type 0000, change a value, save: Willy
  says the plan was updated. Then change the PIN. Start a session with a small plan (2 sets of 2)
  and check the rest between sets, then that the session ends by itself.
- After Phase 2: if your resting arm is a little raised, check the measured resting angle in the
  settings after a session.
- After Phase 1: run `python app_live_cv.py` once and check that the home screen, the tour and a
  session behave exactly as before (the code was reorganised, nothing should look different).

## Recorded English voice (18 Dec 2026)

- Sections 1 to 8 of Willy's English lines are now recorded clips (`assets/willy/voices/en`, a
  `manifest.json` that maps each clip to the sentence it says). `RecordedSpeech` (src/speech.py)
  plays the clip when the sentence matches exactly and uses Piper for everything else, so the
  lines with a variable (names, counts, tips) and every French line are unchanged.
- Slow speech (accessibility) skips the clips: a recording cannot be slowed.
- The clips come from ElevenLabs' free plan: **test files, non-commercial** (licences.md B7).
  Sections E1 to E5 followed on 19 Dec (77 clips, voice Horatius again). On 19 Dec Marwane recorded the rest himself (folder part3): E5.20, E5.21, E6 to E9, 33 clips. **Not recorded:** E6.07, E6.14, E6.15 (no file), and the lines with a variable, whose clip says one fixed value (S3.03, S7.15, S8.06-S8.09; E6.01, E6.09, E6.10 were left out because the number said in the clip is not known). Add each clip to `manifest.json`.

## Side-on view without the hip, and a diagnostic line (19 Dec 2026)

(Replaced in the merge by Zakaria's mechanism: see "Merge of the two branches" at the end.)

- Arm forward (camera beside the patient) needed the near-side hip. A chair, a table or the bottom of the
  picture hides it (Marwane's screen recording: standing close to a low laptop camera), and the app then
  asked to "adjust the framing" and paused tracking. Now, when the shoulder is seen but not the hip, the
  hip is taken straight below the shoulder: the angle is measured **from the vertical** (less precise than
  the trunk line: the patient must stand or sit upright) and, **standing**, the **trunk lean is not measured** (the rep
  reports "tronc" as a missing measure, status "MESURES PARTIELLES", the evaluation "INDETERMINE"). With the physio's
  **Exercice assis** setting on, the patient is taken as upright and the rep is judged as usual. If the shoulder is hidden too,
  nothing changes: "Show your side".
- In the details view (key D) the camera picture shows, side-on, the confidence of the shoulder, hip and
  elbow (`epaule 92% | hanche 41% X | coude 88%`) and says when the vertical is used.

## Side-on view: the patient lock no longer loses the patient

The journal from the real camera (19 Dec) showed the side-on calibration restarting and gaps of 4 to 9 s
with no analysis at all. Cause: the person lock (Phase 5.3) needs both shoulders clearly seen and a
stable shoulder width. Side-on, the far shoulder hides behind the near one and the width changes as the
arm moves, so the lock refused the patient and nothing was analysed.
Fix: while the camera is beside the patient (`processor.side_view`), the lock follows the trunk of the
best-seen side (shoulder and hip, or the shoulder alone) and compares sizes only when both are known.
Front-on behaviour is unchanged. Two new tests in `tests/test_person_lock.py`.

## Side-on calibration that finishes

The second journal (19 Dec, 15:01) showed the side-on calibration restarting every ~6 s and never ending,
even with the patient detected at 90-100%. Two rules built for the front view were too strict side-on,
where the hip and the elbow are inferred and jitter more:
- one single frame with the arm above the rest limit (or the trunk past the lean limit) restarted the
  3 s; now it takes 3 frames in a row (`SIDE_STRAY_FRAMES`);
- the spread (trunk length, arm angle, trunk lean) was judged on every frame with a 3 degree limit; now
  the extreme tenth of the frames at each end is ignored and the limits are 4 degrees and 8% (front-on
  unchanged: 3 degrees and the config value).
A real movement is still refused (a test swings the arm between 0 and 20 degrees).
Each finished window writes its spread to the journal (logger `mouvement.calibration`): number of frames,
trunk, angle and lean spreads with their limits; a restart for a raised arm or a lean writes its value.

## Only real repetitions are counted

Before, any gesture of the arm that crossed the rising threshold (32 degrees) and came back under the rest
threshold (25) was one repetition: scratching, waving or adjusting the camera added 1 to the counter, to be
judged "range too small" afterwards. Now a gesture must also peak at 40% of the way from the rising threshold
to the minimum target (51 degrees with the default 32 -> 80; it follows the plan's own thresholds, so a stiff
shoulder with a lower target still counts) and last at least 1 s in all. Anything less is ignored: not counted,
not numbered, not judged, and Willy says nothing. `RepetitionStateMachine.ignored_gestures` counts them.
An honest attempt that stops short of the target (for instance 60 degrees) still counts and is judged.
The journal gets one line per counted repetition (peak, rise, hold, descent, elbow, trunk, errors) and one per
ignored gesture (logger `mouvement.reps`).

Two tests were adapted to the new rule, with the same assertions:
- `test_short_gap_does_not_earn_hold_time_or_clean_result`: its movement lasted 0.6 s; it now lasts 1.8 s (same
  0.3 s gap).
- `test_the_app_runs_with_the_camera_thread`: the fake camera squeezed the video clock to 12 ms a frame, so a
  repetition lasted a third of a patient's; the wait stays real, the clock is the 30 fps it announces.

## Merge of the two branches (19 Dec 2026, "Zakaria first")

Zakaria's branch (web interface, multi-patient codes, progressive range of motion, Edge voice) is the
reference; Marwane's fixes are merged into it. Details, decisions and open questions: `MERGE_NOTES.md`.

- Side-on without the hip: Zakaria's mechanism stays (trunk length from the ear or nose, angle from the
  vertical, locked to the vertical until recalibration). Marwane's stand-in hip is not kept; his diagnostic
  line and journal lines are. The lean is then "not measured" (the rep can be CORRECT), no longer
  "missing" ("MESURES PARTIELLES"): it shows as blank in the journal and in the diagnostic line.
- Side-on calibration: Marwane's jitter tolerance (3 stray frames, trimmed spread, 4 degrees / 8%) also
  without the hip; the lean is never compared when it is not measured.
- Gesture filter and progressive range of motion: there, a gesture counts when it holds at its own
  maximum or rises 10 degrees above the rising threshold (and lasts 1 s); normal mode is unchanged.
- Voice: the Edge neural voice stays the default; the recorded English clips are an option
  (`audio.recorded_voice: true`). Twelve clips no longer match Zakaria's reworded lines (list in MERGE_NOTES.md).
- Silhouette: `makehuman-male` is the default everywhere (Zakaria's own rule "unconfigured means man"),
  the patient's sex picks the body in the web interface, "classic" stays selectable by the physio.
