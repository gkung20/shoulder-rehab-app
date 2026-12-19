# Application Pipeline, API & Visual Design Contract

## 1. Current Stage Flow (`RehabController` in `src/app_backend.py`)
```mermaid
stateDiagram-v2
    [*] --> auth : startup
    auth --> registered : POST /api/auth/signup (keeps UI language, generates 6-digit code)
    auth --> pain : POST /api/auth/login (code verified)
    registered --> pain : POST /api/auth/continue
    pain --> rest : POST /api/pain/rest (pain >= 7 Stop & Rest Today)
    rest --> pain : POST /api/assessment/restart
    rest --> auth : POST /api/auth/logout
    pain --> preview : POST /api/pain/before (saves Seated/Standing, pain < 7 or force_continue)
    preview --> exercise : POST /api/exercise/start (ex_index 0: abduction)
    exercise --> preview : 2 reps done or Skip (advances to flexion)
    exercise --> pain_after : ex 2 done OR partial reps saved on Feel Pain
    exercise --> summary : Skip both with 0 completed records (skips pain_after)
    exercise --> rest : Feel Pain with 0 reps completed
    pain_after --> summary : POST /api/pain/after
    summary --> preview : POST /api/exercise/redo (Redo Ex 1)
    summary --> pain : POST /api/assessment/restart
```

## 2. HTTP & WebSocket Endpoints (`src/web_server.py`)
| Method & Path | Handler Behavior |
|---|---|
| `GET /` | Serves `src/ui/index.html`; `/static/*` serves `src/ui/`. |
| `GET /api/state` | Returns `controller.state_snapshot()`. |
| `GET /api/accounts` | Lists saved patient summaries (`123456`, `456123`, plus registered users). |
| `POST /api/auth/login` | Validates 6-digit code -> `login_with_code(code)` -> enters `pain` (400 on invalid). |
| `POST /api/auth/signup` | Validates name, age (5..120), sex, arm, seated, reason, language -> `registered`. |
| `POST /api/auth/continue` | `registered` -> `pain`. |
| `POST /api/auth/logout` | Resets active exercise & returns to `auth`. |
| `POST /api/pain/before` | Saves `pain_before` + updated `seated` posture to `profile.json`, flags `high_pain_prompt` if `>= 7` unless `force_continue=true`, else opens Ex 1 `preview`. |
| `POST /api/pain/rest` | Logs high-pain rest check-in (`stops: [{"kind": "pain"}]`) and opens `rest` summary with Willy. |
| `POST /api/pain/after` | Updates today's saved session JSONs with `pain_after` and opens `summary`. |
| `POST /api/exercise/start` | Starts `SessionProcessor(..., progressive_rom=True)`, `SessionLog`, ensures camera/PoseWorker running, activates `AudioCoach`. |
| `POST /api/exercise/redo` | Re-opens preview for chosen exercise (`index=0` redo Ex 1). |
| `POST /api/exercise/pause`, `recalibrate`, `finish`, `hurt` | Studio controls during active exercise (`finish` skips `pain_after` if no exercises had reps; `hurt` saves partial completed reps as `partial=True`). |
| `POST /api/settings/camera`, `cameras/refresh`, `posture`, `language`, `mute`, `mirror` | Live camera switch (also recovers `self.capture` if prior camera failed), manual camera scan, live posture persistence, language, voice mute, video mirror. |
| `POST /api/export/pdf`, `POST /api/assessment/restart` | Exports `bilan.pdf` + CSV + JSONs, or starts a fresh check-in. |
| `GET /api/video/live` | Async multipart MJPEG stream (`Content-Length` + `Cache-Control: no-store`, exits after 10 inactive ticks = 1.5s). Renders centered status/error message if `frame is None`. |
| `GET /api/video/demo` | Async multipart MJPEG stream of 3D MakeHuman `render_3d_stage()` during `preview`. |
| `GET /api/willy.png` | Transparent RGBA PNG snapshot of current `WillyGuide` pose (`260x310`). |
| `WS /ws/state` | Sends JSON `state_snapshot()` every `80ms` (`exercise`/`preview`) or `140ms` (`other`), attaching `"willy_png"` base64 **only when Willy's visual pose key changes**. |

## 3. Willy Sprite & Spoken Bubble Sync
- **Sprites (`src/willy.py`):** `WillyGuide` composites transparent RGBA sprites (`260x310`), updates via `update(ana, mode, proc, mirror, speaking=audio.mouth(now))`, and caches PNG + base64 strings in `_willy_png_cache`.
- **Speech Bubble Sync (`src/app_backend.py`) & Non-Nagging Audio:**
  - Speech bubbles sit tightly attached directly above/beside Willy across Auth, Check-In, Rest Summary, Live Studio, and Summary.
  - Spoken warnings/setup cues (`Cue.SIDE_ON`, `Cue.KEEP_*`, etc.) are deduplicated per exercise (`_spoken_cues_in_ex`) so Willy speaks each distinct correction once without repeating the same sentence aloud, keeping the live text clearly visible in his bubble.
  - During `"exercise"`, `state_snapshot()` tracks `AudioCoach.last_line`, `AudioCoach.speaking`, and `self._spoken_text` for `~3.2-3.4s` whenever Willy speaks an evaluation or record announcement, then reverts smoothly to the phase instruction cue.

## 4. Visual & DOM Performance Contract (`src/ui/`)
- **Libraries (CDN):** `lucide@0.469.0` + `chart.js@4.4.7` (with offline inline SVG chart fallback). Zero stray emojis.
- **Anti-Glitch DOM Rule:** Because WebSocket pushes updates every `80-140ms`, interactive elements (like `#painScaleGrid` buttons, `#cameraSelect` options, `#previewBullets`, `#repSlots`, `#summaryCardsGrid`, and Chart.js canvas) are **never destroyed and recreated per frame** — only `.selected`/`.active` classes or changed diffs mutate DOM nodes.
