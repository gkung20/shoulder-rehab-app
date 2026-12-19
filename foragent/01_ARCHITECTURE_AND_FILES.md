# Architecture & Repository Module Map

## 1. Dual Entrypoint & Runtime Topology
`app_live_cv.py:main()` supports two UI backends controlled by CLI flags:
- **Primary Clinical UI (default):**
  `RehabController` (`src/app_backend.py`) + Starlette/Uvicorn (`src/web_server.py`) + `pywebview` EdgeChromium window (or `--browser`) rendering `src/ui/{index.html, styles.css, app.js}`.
- **Legacy OpenCV UI (`--legacy`):**
  `src/desktop_app.py:App` + PIL/OpenCV canvas (`src/dashboard.py`, `src/home_screen.py`, `src/results_screen.py`, `src/willy_tour.py`). Still actively tested by unit/accessibility tests (`tests/test_accessibility.py`, `tests/test_patient_controls.py`, etc.) — **do not break exports imported by legacy tests**.

```mermaid
flowchart LR
    Cam["VideoCaptureManager\n(src/capture.py)"] --> Worker["PoseWorker\n(src/pose_worker.py)"]
    Worker --> Det["PoseDetector\n(MediaPipe .task + CLAHE)"]
    Det --> Pump["RehabController._pump_loop\n(src/app_backend.py)"]
    Pump --> Proc["SessionProcessor\n(src/session_processor.py)"]
    Proc --> Cal["CalibrationManager"]
    Proc --> FSM["RepetitionStateMachine\n(progressive_rom=True)"]
    FSM --> Rules["RulesEngine"]
    Pump --> Audio["AudioCoach (edge-tts)\n(src/audio_feedback.py)"]
    Pump --> Willy["WillyGuide PNG cache\n(src/willy.py)"]
    Pump --> Web["Starlette + Uvicorn\n(src/web_server.py)"]
    Web -->|WS + REST + MJPEG| UI["Edge WebView2 SPA\n(src/ui/)"]
    Pump --> Store["patient_store + session_store\n(%APPDATA%/Mouvement/patients/)"]
```

## 2. Core Modules by Responsibility

### App Orchestration & Web Layer
| File | Role |
|---|---|
| `app_live_cv.py` | CLI parser (`--camera`, `--exercise`, `--skip-home`, `--browser`, `--legacy`, `--width`, `--height`, `--zoom`, `--model`). |
| `src/app_backend.py` | `RehabController` state machine (`auth` -> `registered` -> `pain` -> `rest` / `preview` -> `exercise` -> `pain_after` -> `summary`), hardware worker pump, JPEG/PNG renderers, voice cue deduplication, PDF export. |
| `src/web_server.py` | Local Starlette app: REST routes (`/api/...`), `ws_state` WebSocket pushing snapshots + diffed base64 Willy PNGs, async MJPEG generators (`/api/video/live`, `/api/video/demo`). |
| `src/ui/index.html`, `styles.css`, `app.js` | Single-page clinical SaaS interface (EN/FR i18n, Lucide v0.469.0 icons, Chart.js v4.4.7 + SVG fallback, full-laptop 2-col auth + full-height live studio). |

### Multi-Patient Persistence
| File | Role |
|---|---|
| `src/patient_store.py` | Per-patient storage under `<data_dir>/patients/<code>/profile.json` and `sessions/*.json`. Auto-seeds **`123456`** (Zakaria Demo, male, right arm, history 24->31 deg Abd / 26->35 deg Flex) and **`456123`** (Sarah Mansour, female, left arm, FR). |
| `src/session_store.py` | Atomic JSON session saving (`SCHEMA = 1`, max 365 files), `previous_best_peak()`. |
| `src/user_profile.py` | `data_dir()` (`MOUVEMENT_DATA_DIR` override -> `%APPDATA%/Mouvement` on Windows), `Plan` dataclass & bounds, `SILHOUETTE_BODIES = ("classic", "makehuman-female", "makehuman-male")`. |

### Capture & Computer Vision
| File | Role |
|---|---|
| `src/capture.py` | `VideoCaptureManager` — uses `cv2.CAP_DSHOW` for index `0` on Windows and `cv2.CAP_ANY` for external/virtual cameras (`idx != 0` e.g. DroidCam). |
| `src/pose_detector.py` | Wraps MediaPipe `PoseLandmarker` (`min_detection_confidence=0.45`, `min_tracking_confidence=0.45`). Applies mild CLAHE contrast boost when mean luma `< 85.0` to aid dim side-profile tracking. Models live in `models/` (`full` default, `lite`, `heavy`). |
| `src/pose_worker.py` | Dedicated daemon thread running `detect()` asynchronously (`PoseWorker.poll()` returns `PoseFrame`), preventing UI stalls. |
| `src/person_lock.py` | Multi-person lock (`num_poses=2` in config) so background passersby don't hijack patient tracking. |

### Biomechanics, Guides & Speech
| File | Role |
|---|---|
| `config/exercise_config.yaml` & `config/exercises/*.yaml` | Prototype thresholds (`abduction.yaml`, `flexion.yaml`, `both_arms.yaml`) loaded by `src/config.py` and `src/exercises.py`. |
| `src/geometry.py`, `src/calibration.py`, `src/smoothing.py`, `src/state_machine.py`, `src/rules_engine.py`, `src/session_processor.py` | Full signal-to-rep diagnostic pipeline (detailed in [02_BIOMECHANICS_AND_DETECTION.md](file:///C:/Users/zakar/OneDrive/Desktop/shoulder-rehab-app/foragent/02_BIOMECHANICS_AND_DETECTION.md)). |
| `src/willy.py` | Composites transparent RGBA layers from `assets/willy/` (`WillyGuide`: waves, points, blinks every 3-6s, idle stretches, cheers on rep/record, mirrors active arm, turns side-on in flexion, animates mouth). |
| `src/silhouette.py` | Draws transparent 3D MakeHuman guide (`makehuman-male` blue, `makehuman-female` rose-pink, `front` and `side/` sprites), progressive arc wedge + golden previous-best line + reactive pacing (`SilhouetteGuide`), and `seated=True` laptop framing with `_draw_chair_guide()` chair contour. |
| `src/exercise_preview.py` | `render_3d_stage()` animates the 3D MakeHuman body demonstrating Abduction or Flexion (`seated=True/False`) with full movement arc & golden prior best marker for Preview. |
| `tests/test_new_pipeline.py` | End-to-end tests (`5` cases) covering `123456`/`456123` accounts, signup, full `2x2` assessment + PDF export, HTTP routes + `/api/willy.png`, posture switch, `rest` stage, partial pain-stop, hip stability, voice dedup, and seated silhouettes. |
| `src/audio_feedback.py`, `src/speech.py`, `src/lip_sync.py`, `src/willy_lines.py` | Non-blocking TTS queue (`edge-tts` default `fr-FR-EloiseNeural` / `en-US-AnaNeural` with `willy_pitch: 1.45` cartoon pitch, local cache + `piper-tts` / Windows SAPI fallbacks) + `LipTrack` 40ms loudness mouth shape sync (`AudioCoach.mouth()`). Note `assets/willy/lines.yaml` holds bilingual tour/coach lines. |
| `src/history_export.py` & `src/report_generator.py` | Generates ReportLab `bilan.pdf` + Matplotlib trend chart + UTF-8-SIG `mouvements.csv` + raw JSON copies into `Documents/Mouvement/bilan_<timestamp>/` (`MOUVEMENT_EXPORT_DIR` overrides). |

### Legacy OpenCV Screen Modules (Retained for `--legacy` & Shared Tests)
`src/desktop_app.py`, `src/dashboard.py`, `src/home_screen.py`, `src/pain_screen.py`, `src/physio_settings.py`, `src/results_screen.py`, `src/layout.py`, `src/patient_controls.py`, `src/willy_overlay.py`, `src/willy_tour.py`, `src/window_viewport.py`, `src/accessibility.py`, `src/chattiness.py`, `src/motivation.py`, `src/notice_screen.py`, `src/safety.py`, `src/session_plan.py`.
> Always check `Select-String -Path tests/*.py` before renaming helpers imported from legacy modules (`test_accessibility.py`, `test_ui_upgrades.py`, `test_patient_controls.py`, `test_physio_settings.py`, etc.).
