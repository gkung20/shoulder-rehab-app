"""Backend session coordinator for the clinical Shoulder Rehab Studio UI.

Manages multi-user login/registration (6-digit codes), pre/post pain checks, the fixed
2-exercise x 2-rep protocol (abduction -> flexion) with progressive hold-at-max ROM,
live camera/pose streaming, audio cues during active exercise only, and PDF report export.
"""
from __future__ import annotations

import base64
from collections import OrderedDict
import math
import sys
import threading
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from src import history_export, patient_store, session_store
from src.audio_feedback import AudioCoach
from src.capture import VideoCaptureManager
from src.config import ExerciseConfig
from src.cues import Cue
from src.exercise_preview import render_3d_stage
from src.exercises import get_exercise
from src.i18n import tr
from src.patient_store import PatientAccount
from src.pose_detector import PoseDetector, installed_pose_model
from src.pose_worker import PoseWorker
from src.rules_engine import FeedbackLevel
from src.willy_lines import cue_line_id, result_line
from src.session_processor import FrameAnalysis, SessionProcessor
from src.session_store import SessionLog
from src.silhouette import SilhouetteGuide, draw_silhouette, patient_alignment, side_alignment, side_facing, use_body
from src.state_machine import ExercisePhase
from src.user_profile import Plan
from src.willy import WillyGuide, exercise_screen_side

EXERCISES_ORDER = ("abduction", "flexion")
FIXED_REPS = 2
# The studio's voice coaching. The configured profile (config/exercise_config.yaml) is the desktop
# app's: "essential" never speaks an INFO cue such as "peak recorded, lower" and announces a result
# every 5 repetitions, so a 2-repetition protocol would stay silent. The studio speaks every phase.
WEB_COACHING = {"min_interval_sec": 5.0, "repeat_cooldown_sec": 15.0, "guidance_mode": "complete",
                "warning_persistence_sec": 1.2, "announce_every_reps": 1}


def web_audio_settings(settings):
    """The configured voice (backend, voices, speed, pitch) with the studio's coaching profile."""
    return replace(settings, **WEB_COACHING)
HIGH_PAIN_THRESHOLD = 7


def detect_cameras(max_indices: int = 3) -> list[dict]:
    """Probe available camera indices cleanly without stalling startup."""
    found = []
    for idx in range(max_indices):
        backend = cv2.CAP_DSHOW if (sys.platform == "win32" and idx == 0) else cv2.CAP_ANY
        try:
            cap = cv2.VideoCapture(idx, backend)
            opened = cap.isOpened()
            cap.release()
            if opened:
                label = f"Camera {idx}" if idx == 0 else f"External / Virtual Camera {idx}"
                found.append({"index": idx, "label": label})
        except Exception:
            continue
    return found or [{"index": 0, "label": "Camera 0"}]


class RehabController:
    """Thread-safe state & hardware controller backing both the web UI and headless tests."""

    def __init__(
        self,
        config: Optional[ExerciseConfig] = None,
        *,
        camera_index: Optional[int] = None,
        use_hardware: bool = True,
        base_dir: Optional[Path] = None,
        audio=None,
    ):
        self.config = config or ExerciseConfig.from_yaml()
        self.base_dir = base_dir
        self.use_hardware = use_hardware
        self.camera_index = camera_index if camera_index is not None else self.config.camera.index
        self.cameras = [{"index": self.camera_index, "label": f"Camera {self.camera_index}"}]

        self.lock = threading.RLock()
        self.stage = "auth"          # auth | registered | pain | rest | preview | exercise | pain_after | summary
        self.language = "en"
        self.muted = False
        self.mirror = True
        self.paused = False
        self.error = ""
        self.loading_pose = False

        self.patient: Optional[PatientAccount] = None
        self.just_registered_code: Optional[str] = None
        self.pain_before: Optional[int] = None
        self.pain_after: Optional[int] = None
        self.gentle_mode = False
        self.high_pain_prompt = False

        self.ex_index = 0
        self.processor: Optional[SessionProcessor] = None
        self.analysis: Optional[FrameAnalysis] = None
        self.alignment: Optional[tuple] = None
        self.log: Optional[SessionLog] = None
        self.session_t0 = 0.0
        self.now_sec = 0.0
        self.last_seq = 0
        self.fps = 0.0
        self.latest_frame: Optional[np.ndarray] = None
        self.guide = SilhouetteGuide()
        self.completed_records: dict[str, dict] = {}
        self.previous_bests: dict[str, Optional[float]] = {"abduction": None, "flexion": None}
        self._best_announced = False
        self._last_recorded_flash_at = 0.0
        self._cal_done_flash_until = 0.0
        self._was_calibrating = False
        self._spoken_text = ""
        self._spoken_at = 0.0
        self._spoken_cues_in_ex: set[str] = set()
        self._last_spoken_hold_rep = -1
        self._demo_t0 = time.monotonic()
        self.last_export_folder: Optional[str] = None

        self.audio = audio
        self.capture: Optional[VideoCaptureManager] = None
        self.detector: Optional[PoseDetector] = None
        self.worker: Optional[PoseWorker] = None
        self._stop_event = threading.Event()
        self._pump_thread: Optional[threading.Thread] = None
        self._pose_ready_thread: Optional[threading.Thread] = None

        self._willy_lock = threading.Lock()
        self._willy: Optional[WillyGuide] = None
        self._willy_failed = False
        self._willy_last_stage: Optional[str] = None
        self._willy_png_cache: OrderedDict[tuple, tuple[bytes, str]] = OrderedDict()

        patient_store.ensure_seed_patients(self.base_dir)
        if self.use_hardware:
            self._start_background_init()

    # ------------------------------------------------------------------ Hardware lifecycle
    def _start_background_init(self) -> None:
        if self.audio is None:
            try:
                self.audio = AudioCoach.from_config(web_audio_settings(self.config.audio), enabled=True,
                                                    language=self.language)
            except Exception:
                self.audio = None
        self._pose_ready_thread = threading.Thread(target=self._warmup_hardware, name="rehab-hw-init", daemon=True)
        self._pose_ready_thread.start()

    def _warmup_hardware(self) -> None:
        with self.lock:
            self.loading_pose = True
        try:
            self.cameras = detect_cameras()
            if all(c["index"] != self.camera_index for c in self.cameras):
                self.cameras.insert(0, {"index": self.camera_index, "label": f"Camera {self.camera_index}"})
            model_variant = installed_pose_model(self.config.pose.model)
            det = PoseDetector(model_variant=model_variant, num_poses=self.config.pose.num_poses)
            with self.lock:
                self.detector = det
        except Exception as exc:
            with self.lock:
                self.error = str(exc)
        finally:
            with self.lock:
                self.loading_pose = False

    def _ensure_camera_running(self) -> None:
        if not self.use_hardware:
            return
        if self._pose_ready_thread is not None and self._pose_ready_thread.is_alive():
            self._pose_ready_thread.join(timeout=15.0)
        if self.detector is None:
            model_variant = installed_pose_model(self.config.pose.model)
            self.detector = PoseDetector(model_variant=model_variant, num_poses=self.config.pose.num_poses)
        if self.capture is None:
            c = self.config.camera
            cap = VideoCaptureManager(
                camera_index=self.camera_index, width=c.width, height=c.height,
                target_fps=c.fps, zoom=c.zoom, mirror=False,
            )
            if not cap.open():
                self.error = f"Unable to open camera {self.camera_index}"
                return
            self.capture = cap
            self.error = ""
        if self.worker is None and self.capture is not None and self.detector is not None:
            self.worker = PoseWorker(
                self.capture, self.detector,
                threaded=self.config.performance.pose_thread,
                clock=lambda: time.monotonic(),
            )
            self.worker.want_pose = True
            self.worker.start()
        if self._pump_thread is None or not self._pump_thread.is_alive():
            self._stop_event.clear()
            self._pump_thread = threading.Thread(target=self._pump_loop, name="rehab-pump", daemon=True)
            self._pump_thread.start()

    def _set_pose_active(self, active: bool) -> None:
        if self.worker is not None:
            self.worker.want_pose = bool(active)

    def _pump_loop(self) -> None:
        while not self._stop_event.is_set():
            worker = self.worker
            if worker is None:
                time.sleep(0.03)
                continue
            try:
                result = worker.poll()
            except Exception as exc:
                with self.lock:
                    self.error = str(exc)
                time.sleep(0.1)
                continue
            if result is not None and not result.ok and result.error:
                with self.lock:
                    self.error = str(result.error)
            elif result is not None and result.ok and result.seq != self.last_seq:
                self.last_seq = result.seq
                with self.lock:
                    if self.error:
                        self.error = ""
                self._on_worker_result(result)
            time.sleep(0.015)

    def _on_worker_result(self, result) -> None:
        frame = result.frame
        if frame is None:
            return
        with self.lock:
            self.latest_frame = frame
            self.fps = result.fps or 0.0
            ts_sec = max(self.now_sec + 1e-4, result.timestamp_ms / 1000.0)
            self.now_sec = ts_sec
            if self.stage == "exercise" and not self.paused and self.processor is not None:
                landmarks = result.landmarks if result.detected else None
                world = result.world if result.detected else None
                self.process_frame(frame, landmarks, world, ts_sec)

    def close(self) -> None:
        self._stop_event.set()
        if self.worker is not None:
            self.worker.stop()
            self.worker = None
        if self.capture is not None:
            self.capture.release()
            self.capture = None
        if self.detector is not None:
            self.detector.close()
            self.detector = None
        if self.audio is not None:
            try:
                self.audio.stop()
            except Exception:
                pass

    # ------------------------------------------------------------------ Auth & Navigation
    def list_accounts(self) -> list[dict]:
        return patient_store.list_accounts(self.base_dir)

    def login_with_code(self, code: str) -> dict:
        acc = patient_store.authenticate_patient(code, self.base_dir)
        if acc is None:
            raise ValueError("Invalid 6-digit access code")
        with self.lock:
            self._reset_session_state()
            self.patient = acc
            self.language = acc.language
            use_body(acc.silhouette_body)
            self._sync_audio_language()
            self.stage = "pain"
            return self.state_snapshot()

    def signup_patient(self, payload: dict) -> dict:
        lang = payload.get("language") or self.language
        acc = patient_store.register_patient(
            name=payload.get("name", ""),
            age=int(payload.get("age", 35)),
            sex=payload.get("sex", "male"),
            arm=payload.get("arm", "right"),
            seated=bool(payload.get("seated", True)),
            reason=payload.get("reason", ""),
            language="fr" if lang == "fr" else "en",
            base_dir=self.base_dir,
        )
        with self.lock:
            self._reset_session_state()
            self.patient = acc
            self.language = acc.language
            self._sync_audio_language()
            self.just_registered_code = acc.code
            use_body(acc.silhouette_body)
            self.stage = "registered"
            return self.state_snapshot()

    def continue_from_code(self) -> dict:
        with self.lock:
            if self.patient is None:
                self.stage = "auth"
            else:
                self.stage = "pain"
            return self.state_snapshot()

    def logout(self) -> dict:
        with self.lock:
            self._stop_active_exercise()
            self._reset_session_state()
            self.patient = None
            self.stage = "auth"
            return self.state_snapshot()

    def _reset_session_state(self) -> None:
        self.pain_before = None
        self.pain_after = None
        self.gentle_mode = False
        self.high_pain_prompt = False
        self.ex_index = 0
        self.completed_records = {}
        self.previous_bests = {"abduction": None, "flexion": None}
        self.last_export_folder = None
        self._best_announced = False
        self._last_recorded_flash_at = 0.0
        self._cal_done_flash_until = 0.0
        self._was_calibrating = False
        self._spoken_text = ""
        self._spoken_at = 0.0
        self.error = ""
        self._stop_active_exercise()

    def _stop_active_exercise(self) -> None:
        self._set_pose_active(False)
        self.paused = False
        self.processor = None
        self.analysis = None
        self.alignment = None
        self.log = None
        self._was_calibrating = False
        self._cal_done_flash_until = 0.0
        self._spoken_text = ""
        self._spoken_at = 0.0
        self._spoken_cues_in_ex.clear()
        self._last_spoken_hold_rep = -1
        if self.audio is not None:
            try:
                self.audio.silence()
            except Exception:
                pass

    # ------------------------------------------------------------------ Pain & Protocol flow
    def set_posture(self, seated: bool) -> dict:
        with self.lock:
            if self.patient is not None:
                self.patient = replace(self.patient, seated=bool(seated))
                patient_store.save_patient(self.patient, self.base_dir)
            return self.state_snapshot()

    def submit_pain_before(self, level: int, *, seated: Optional[bool] = None, force_continue: bool = False) -> dict:
        pain = max(0, min(10, int(level)))
        with self.lock:
            if self.patient is None:
                raise RuntimeError("No signed-in patient")
            if seated is not None and bool(seated) != self.patient.seated:
                self.patient = replace(self.patient, seated=bool(seated))
                patient_store.save_patient(self.patient, self.base_dir)
            self.pain_before = pain
            if pain >= HIGH_PAIN_THRESHOLD and not force_continue:
                self.high_pain_prompt = True
                return self.state_snapshot()
            self.high_pain_prompt = False
            self.gentle_mode = pain >= 4
            self.ex_index = 0
            self.completed_records = {}
            self._load_previous_bests()
            self._prepare_preview(0)
            return self.state_snapshot()

    def stop_for_pain(self, level: Optional[int] = None, seated: Optional[bool] = None) -> dict:
        """Stop gently on severe pain, log a rest-day check-in, and show Willy's rest summary."""
        with self.lock:
            if self.patient is None:
                raise RuntimeError("No signed-in patient")
            if seated is not None:
                self.patient = replace(self.patient, seated=bool(seated))
                patient_store.save_patient(self.patient, self.base_dir)
            if level is not None:
                self.pain_before = max(0, min(10, int(level)))
            self.high_pain_prompt = False
            plan = Plan(exercise="abduction", arm=self.patient.arm, reps_per_set=FIXED_REPS, sets=1, seated=self.patient.seated)
            log = SessionLog.start("abduction", self.patient.arm, plan)
            log.pain_before = self.pain_before
            log.pain_after = self.pain_before
            log.gentle = True
            log.add_stop("pain", 0.0)
            rec = log.record(partial=True)
            sdir = patient_store.patient_sessions_dir(self.patient.code, self.base_dir)
            session_store.save_session(rec, directory=sdir)
            self.stage = "rest"
            return self.state_snapshot()

    def redo_exercise(self, index: int = 0) -> dict:
        with self.lock:
            if self.patient is None:
                raise RuntimeError("No signed-in patient")
            idx = max(0, min(len(EXERCISES_ORDER) - 1, int(index)))
            self._load_previous_bests()
            self._prepare_preview(idx)
            return self.state_snapshot()

    def _load_previous_bests(self) -> None:
        if self.patient is None:
            return
        sdir = patient_store.patient_sessions_dir(self.patient.code, self.base_dir)
        for ex_id in EXERCISES_ORDER:
            best, _ = session_store.previous_best_peak(ex_id, self.patient.arm, directory=sdir)
            self.previous_bests[ex_id] = best

    def _prepare_preview(self, index: int) -> None:
        self._stop_active_exercise()
        self.ex_index = index
        self._demo_t0 = time.monotonic()
        self.stage = "preview"

    def start_current_exercise(self) -> dict:
        with self.lock:
            if self.patient is None:
                raise RuntimeError("No signed-in patient")
            ex_id = EXERCISES_ORDER[self.ex_index]
            exercise = get_exercise(ex_id)
            use_body(self.patient.silhouette_body)
            plan = Plan(
                exercise=ex_id,
                arm=self.patient.arm,
                reps_per_set=FIXED_REPS,
                sets=1,
                seated=self.patient.seated,
            )
            self.processor = SessionProcessor(
                self.config,
                self.patient.arm,
                exercise=exercise,
                plan=plan,
                progressive_rom=True,
            )
            self.processor.previous_best_deg = self.previous_bests.get(ex_id)
            self._best_announced = False
            self._last_recorded_flash_at = 0.0
            self._cal_done_flash_until = 0.0
            self._was_calibrating = True
            self.paused = False
            self.guide = SilhouetteGuide()
            self.analysis = FrameAnalysis(self.now_sec, metrics={})
            self.alignment = None
            self.log = SessionLog.start(ex_id, self.patient.arm, plan)
            self.log.plan["progressive_rom"] = True
            self.log.pain_before = self.pain_before
            self.log.gentle = self.gentle_mode
            self.session_t0 = self.now_sec
            self.stage = "exercise"
            if self.audio is not None:
                self.audio.begin_session()
        self._ensure_camera_running()
        self._set_pose_active(True)
        with self.lock:
            return self.state_snapshot()

    def jump_to_exercise(self, ex_id: str, code: str = "123456") -> dict:
        """Dev helper (--exercise 2 --skip-home): sign into demo account and enter exercise."""
        self.login_with_code(code)
        with self.lock:
            self.pain_before = 0
            self.gentle_mode = False
            self._load_previous_bests()
            idx = EXERCISES_ORDER.index(ex_id) if ex_id in EXERCISES_ORDER else 0
            self.ex_index = idx
        return self.start_current_exercise()

    def process_frame(self, frame: np.ndarray, landmarks, world_landmarks, ts_sec: float) -> FrameAnalysis:
        """Run one pose frame through SessionProcessor, advance reps, and handle completion."""
        proc = self.processor
        if proc is None:
            return FrameAnalysis(ts_sec, metrics={})
        h, w = frame.shape[:2]
        analysis = proc.process(landmarks, world_landmarks, w, h, ts_sec)
        self.analysis = analysis
        min_vis = proc.config.filtering.min_landmark_visibility
        if landmarks and len(landmarks) >= 33:
            seated_now = bool(self.patient.seated) if self.patient else False
            min_s, max_s = (0.65, 1.45) if seated_now else (0.70, 1.32)
            if proc.side_view:
                self.alignment = side_alignment(landmarks, world_landmarks, w, h, proc.arm, self.mirror,
                                                min_vis, min_scale=min_s, max_scale=max_s, seated=seated_now)
            else:
                side = exercise_screen_side(proc.arm, self.mirror)
                self.alignment = patient_alignment(landmarks, w, h, self.mirror, min_visibility=min_vis,
                                                   side=side, min_scale=min_s, max_scale=max_s, seated=seated_now)
        else:
            self.alignment = None

        now_wall = time.monotonic()
        is_cal = analysis.status == "CALIBRATION"
        if self._was_calibrating and not is_cal:
            self._cal_done_flash_until = now_wall + 2.4
        self._was_calibrating = is_cal

        if analysis.cue.code == Cue.HOLD_DONE_LOWER:
            self._last_recorded_flash_at = now_wall

        if self.audio is not None and not self.muted:
            cue_code = analysis.cue.code
            if cue_code is not None and (
                analysis.cue.level == FeedbackLevel.WARNING
                or cue_code in (
                    Cue.CAL_DONE, Cue.CAL_DONE_TIGHT, Cue.HOLD_DONE_LOWER, Cue.SIDE_ON, Cue.WRONG_SIDE,
                    Cue.SHOW_SIDE, Cue.SHOULDERS_READY_SHOW_ELBOW,
                )
            ):
                rep_idx = len(self.log.reps) if self.log else 0
                if cue_code == Cue.HOLD_DONE_LOWER:
                    should_speak = rep_idx != self._last_spoken_hold_rep
                else:
                    should_speak = cue_code.value not in self._spoken_cues_in_ex
                if should_speak and self.audio.speak_cue(analysis.cue):
                    if cue_code == Cue.HOLD_DONE_LOWER:
                        self._last_spoken_hold_rep = rep_idx
                    else:
                        self._spoken_cues_in_ex.add(cue_code.value)
                    lid = cue_line_id(analysis.cue)
                    script = getattr(self.audio, "script", None)
                    if lid is not None and script is not None:
                        self._spoken_text = script.line(lid, self.language).text
                    else:
                        self._spoken_text = analysis.cue.message if self.language == "fr" else tr(analysis.cue.message, "en")
                    self._spoken_at = now_wall

        if analysis.new_evaluation is not None:
            ev = analysis.new_evaluation
            if self.log is not None:
                self.log.add_rep(ev, max(0.0, ts_sec - self.session_t0))
            if self.audio is not None and not self.muted:
                self.audio.speak_evaluation(ev)
                script = getattr(self.audio, "script", None)
                if script is not None:
                    try:
                        self._spoken_text = result_line(script, ev, self.language).text
                        self._spoken_at = now_wall
                    except Exception:
                        pass
                peak = getattr(ev.metrics, "peak_abduction_deg", None)
                prev = proc.previous_best_deg
                if prev is not None and peak is not None and not self._best_announced and peak >= prev + 1.0:
                    self._best_announced = True
                    # Speak short record celebration cleanly.
                    delta = max(1, round(peak - prev))
                    txt = (f"Nouveau record ! Plus {delta} degrés." if self.language == "fr"
                           else f"New best! Up {delta} degrees.")
                    if self.audio.say(txt, self.language, interrupt=False):
                        self._spoken_text = txt
                        self._spoken_at = now_wall
            if self.log is not None and len(self.log.reps) >= FIXED_REPS:
                self._complete_current_exercise()
        return analysis

    def _complete_current_exercise(self, *, partial: bool = False) -> None:
        if self.patient is None or self.log is None or self.processor is None:
            return
        ex_id = EXERCISES_ORDER[self.ex_index]
        rec = self.log.record(
            model=str(self.processor.model_info.get("file", "")),
            fps=self.fps,
            resting_angle=self.processor.resting_angle,
            partial=partial,
        )
        sdir = patient_store.patient_sessions_dir(self.patient.code, self.base_dir)
        session_store.save_session(rec, directory=sdir)
        self.completed_records[ex_id] = rec
        self._stop_active_exercise()
        if not partial and self.ex_index + 1 < len(EXERCISES_ORDER):
            self._prepare_preview(self.ex_index + 1)
        elif not partial:
            self.stage = "pain_after"
        else:
            self.stage = "pain_after" if self.completed_records else "summary"

    def finish_exercise_early(self) -> dict:
        with self.lock:
            if self.stage == "exercise" and self.log is not None:
                if self.log.reps:
                    self._complete_current_exercise(partial=False)
                else:
                    self._stop_active_exercise()
                    if self.ex_index + 1 < len(EXERCISES_ORDER):
                        self._prepare_preview(self.ex_index + 1)
                    else:
                        self.stage = "pain_after" if self.completed_records else "summary"
            return self.state_snapshot()

    def submit_pain_after(self, level: int) -> dict:
        pain = max(0, min(10, int(level)))
        with self.lock:
            self.pain_after = pain
            # Update pain_after on saved logs from this session if any.
            if self.patient is not None:
                sdir = patient_store.patient_sessions_dir(self.patient.code, self.base_dir)
                for path in session_store.session_files(sdir):
                    try:
                        raw = path.read_text(encoding="utf-8")
                        import json
                        data = json.loads(raw)
                        if data.get("started_at") in {r.get("started_at") for r in self.completed_records.values()}:
                            data["pain_after"] = pain
                            patient_store._atomic_write_json(path, data)
                    except Exception:
                        continue
                for rec in self.completed_records.values():
                    rec["pain_after"] = pain
            self.stage = "summary"
            return self.state_snapshot()

    def toggle_pause(self) -> dict:
        with self.lock:
            if self.stage == "exercise":
                self.paused = not self.paused
                self._set_pose_active(not self.paused)
                if self.paused and self.processor is not None:
                    self.processor.finish()
            return self.state_snapshot()

    def recalibrate(self) -> dict:
        with self.lock:
            if self.stage == "exercise" and self.processor is not None:
                self.paused = False
                self._spoken_cues_in_ex.clear()
                self._last_spoken_hold_rep = -1
                self._set_pose_active(True)
                self.processor.recalibrate(self.processor.arm, self.now_sec)
            return self.state_snapshot()

    def report_pain_stop(self) -> dict:
        with self.lock:
            if self.stage == "exercise":
                if self.log is not None:
                    self.log.add_stop("pain", max(0.0, self.now_sec - self.session_t0))
                    if self.log.reps:
                        self._complete_current_exercise(partial=True)
                        return self.state_snapshot()
                self._stop_active_exercise()
                self.stage = "pain_after" if self.completed_records else "rest"
            return self.state_snapshot()

    def switch_camera(self, index: int) -> dict:
        idx = int(index)
        with self.lock:
            if idx == self.camera_index and self.capture is not None:
                return self.state_snapshot()
            previous = self.camera_index
            self.camera_index = idx
            if all(c["index"] != idx for c in self.cameras):
                self.cameras.append({"index": idx, "label": f"Camera {idx}" if idx == 0 else f"External / Virtual Camera {idx}"})
            if self.capture is not None:
                if self.worker is not None:
                    self.worker.stop()
                self.capture.camera_index = idx
                if not self.capture.reconnect():
                    self.capture.camera_index = previous
                    self.camera_index = previous
                    self.capture.reconnect()
                    self.error = f"Camera {idx} unavailable"
                else:
                    self.error = ""
                if self.worker is not None:
                    self.worker.start()
            elif self.stage == "exercise":
                self._ensure_camera_running()
                self._set_pose_active(not self.paused)
            return self.state_snapshot()

    def refresh_cameras(self) -> dict:
        probed = detect_cameras(max_indices=4)
        with self.lock:
            current_label = f"Camera {self.camera_index}" if self.camera_index == 0 else f"External / Virtual Camera {self.camera_index}"
            if all(c["index"] != self.camera_index for c in probed):
                probed.insert(0, {"index": self.camera_index, "label": current_label})
            self.cameras = probed
            return self.state_snapshot()

    def set_language(self, lang: str) -> dict:
        with self.lock:
            self.language = "fr" if lang == "fr" else "en"
            self._sync_audio_language()
            return self.state_snapshot()

    def _sync_audio_language(self) -> None:
        if self.audio is not None:
            try:
                self.audio.set_language(self.language)
            except Exception:
                pass

    def toggle_mute(self) -> dict:
        with self.lock:
            self.muted = not self.muted
            if self.audio is not None:
                try:
                    self.audio.enabled = not self.muted
                    if self.muted:
                        self.audio.silence()
                except Exception:
                    pass
            return self.state_snapshot()

    def toggle_mirror(self) -> dict:
        with self.lock:
            self.mirror = not self.mirror
            return self.state_snapshot()

    def restart_assessment(self) -> dict:
        with self.lock:
            self.pain_before = None
            self.pain_after = None
            self.completed_records = {}
            self.ex_index = 0
            self.last_export_folder = None
            self.stage = "pain"
            return self.state_snapshot()

    def export_pdf(self) -> dict:
        with self.lock:
            if self.patient is None:
                raise RuntimeError("No signed-in patient")
            sdir = patient_store.patient_sessions_dir(self.patient.code, self.base_dir)
            records = session_store.load_sessions(directory=sdir)
            ex_name = "Abduction & Flexion"
            plan_dict = asdict(Plan(arm=self.patient.arm, reps_per_set=FIXED_REPS, sets=1, seated=self.patient.seated))
            plan_dict["progressive_rom"] = True
            folder = history_export.export_history(
                records, "30", self.language,
                plan_dict,
                self.patient.name, self.patient.arm, exercise=ex_name,
            )
            self.last_export_folder = str(folder)
            return {"folder": str(folder), "state": self.state_snapshot()}

    # ------------------------------------------------------------------ MJPEG Video Renders
    def render_live_jpeg(self) -> bytes:
        with self.lock:
            frame = self.latest_frame.copy() if self.latest_frame is not None else None
            proc = self.processor
            ana = self.analysis
            align = self.alignment
            mirror = self.mirror
            lang = self.language
            patient = self.patient
            err = self.error

        if frame is None:
            frame = np.full((540, 960, 3), 38, dtype=np.uint8)
            msg = err or ("Connexion camera..." if lang == "fr" else "Connecting camera...")
            cv2.putText(frame, msg[:56], (48, 275), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (210, 224, 232), 2, cv2.LINE_AA)
        elif mirror:
            frame = cv2.flip(frame, 1)
        if patient is not None:
            use_body(patient.silhouette_body)
        if proc is not None and ana is not None:
            h, w = frame.shape[:2]
            status = getattr(ana, "status", "")
            calibrating = status == "CALIBRATION"
            user_angle = (ana.metrics or {}).get("abduction")
            target = min(125.0, proc.previous_best_deg + 5.0) if proc.previous_best_deg is not None else 90.0
            hold = proc.config.timing.min_hold_time_sec
            tracking_ok = status not in ("CALIBRATION", "SUIVI PERDU", "POSITION A AJUSTER", "EPAULES PRETES")
            self.guide.advance("running", time.monotonic(), phase=ana.phase, angle=user_angle,
                               target=target, hold=hold, tracking_ok=tracking_ok)
            s_angle, _ = self.guide.step(target, hold, reactive=True)
            ghost = self.guide.ghost_angle(target, hold)
            side = side_facing(proc.arm, mirror) if proc.side_view else exercise_screen_side(proc.arm, mirror)
            seated_now = bool(patient.seated) if patient is not None else False
            draw_silhouette(
                frame, s_angle, side, align, side_view=proc.side_view,
                show_guides=not calibrating, patient_angle=user_angle,
                ghost_angle=ghost, lang=lang, progressive_rom=True,
                previous_best=proc.previous_best_deg, session_best=proc.session_best_deg,
                seated=seated_now,
            )
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 82])
        return buf.tobytes() if ok else b""

    def render_demo_jpeg(self) -> bytes:
        with self.lock:
            ex_id = EXERCISES_ORDER[self.ex_index]
            arm = self.patient.arm if self.patient else "right"
            body = self.patient.silhouette_body if self.patient else "makehuman-male"
            seated_now = bool(self.patient.seated) if self.patient else False
            prev_best = self.previous_bests.get(ex_id)
            lang = self.language
            elapsed = time.monotonic() - self._demo_t0
        img = render_3d_stage(
            640, 480, ex_id, elapsed,
            arm=arm, body_name=body, hold=0.8, language=lang,
            previous_best=prev_best, progressive_rom=True, seated=seated_now,
        )
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return buf.tobytes() if ok else b""

    # ------------------------------------------------------------------ Animated Willy Companion
    def _ensure_willy(self) -> Optional[WillyGuide]:
        if self._willy_failed:
            return None
        if self._willy is None:
            try:
                self._willy = WillyGuide()
            except Exception:
                self._willy_failed = True
                return None
        return self._willy

    def render_willy_png(self, width: int = 260, height: int = 310) -> tuple[Optional[tuple], bytes, str]:
        """Advance Willy companion synced to live analysis/voice and return (cache_key, png_bytes, b64)."""
        with self.lock:
            stage = self.stage
            paused = self.paused
            ana = self.analysis
            proc = self.processor
            mirror = self.mirror
            arm = self.patient.arm if self.patient else "right"
            ex_id = EXERCISES_ORDER[self.ex_index]
            demo_t0 = self._demo_t0
            audio = self.audio

        now = time.monotonic()
        speaking = audio.mouth(now) if audio is not None else False
        if stage in ("summary", "pain_after", "rest"):
            mode = "finished" if stage != "rest" else "ready"
        elif stage == "exercise":
            mode = "paused" if paused else "running"
        else:
            mode = "ready"

        with self._willy_lock:
            willy = self._ensure_willy()
            if willy is None:
                return None, b"", ""
            stage_changed = stage != self._willy_last_stage
            self._willy_last_stage = stage

            if stage == "preview":
                side_view = ex_id == "flexion"
                if stage_changed or willy._act != "demo":
                    willy.perform("demo", now=now)
                willy.demo_side = exercise_screen_side(arm, mirror)
                willy.demo_angle = 48.0 + 44.0 * math.sin((now - demo_t0) * 1.4 - math.pi / 2.0)

                class _DemoProc:
                    def __init__(self, sv, a):
                        self.side_view = sv
                        self.arm = a

                proc_for_willy = _DemoProc(side_view, arm)
                ana_for_willy = None
            else:
                if stage_changed and stage != "exercise":
                    act = "wave" if stage in ("auth", "registered", "pain") else "cheer" if stage == "summary" else "nod" if stage == "rest" else "idle"
                    willy.perform(act, now=now)
                elif stage == "exercise" and stage_changed:
                    willy._act = None
                proc_for_willy = proc
                ana_for_willy = ana

            pose = willy.update(ana_for_willy, mode, proc_for_willy, mirror=mirror, speaking=speaking, now=now)
            key = (
                width, height, pose.side,
                willy._arm_layer("L", pose), willy._arm_layer("R", pose),
                willy._head_layer(pose), round(pose.bob), round(pose.tilt, 1),
            )
            cached = self._willy_png_cache.get(key)
            if cached is not None:
                self._willy_png_cache.move_to_end(key)
                return key, cached[0], cached[1]

            rgba = willy.render(width, height)
            bgra = cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA)
            ok, buf = cv2.imencode(".png", bgra)
            if not ok:
                return key, b"", ""
            png_bytes = buf.tobytes()
            b64 = base64.b64encode(png_bytes).decode("ascii")
            self._willy_png_cache[key] = (png_bytes, b64)
            if len(self._willy_png_cache) > 160:
                self._willy_png_cache.popitem(last=False)
            return key, png_bytes, b64

    def render_willy_b64(self, width: int = 260, height: int = 310) -> tuple[Optional[tuple], str]:
        key, _png, b64 = self.render_willy_png(width=width, height=height)
        return key, b64

    def render_willy_bytes(self, width: int = 260, height: int = 310) -> bytes:
        _key, png_bytes, _b64 = self.render_willy_png(width=width, height=height)
        return png_bytes

    # ------------------------------------------------------------------ JSON State Snapshot
    def state_snapshot(self) -> dict:
        with self.lock:
            ex_id = EXERCISES_ORDER[self.ex_index]
            exercise = get_exercise(ex_id)
            arm = self.patient.arm if self.patient else "right"
            prev_best = self.previous_bests.get(ex_id)
            history = patient_store.patient_history(self.patient.code, self.base_dir) if self.patient else None

            live_info = None
            if self.stage == "exercise" and self.processor is not None:
                ana = self.analysis or FrameAnalysis(0.0, metrics={})
                m = ana.metrics or {}
                cal_prog = ana.calibration_progress
                calibrating = ana.status == "CALIBRATION"
                title, subtitle = self._instruction_copy(ana, calibrating)
                reps = self.log.reps if self.log else []
                now_wall = time.monotonic()
                recorded_flash = (now_wall - self._last_recorded_flash_at) < 2.2
                cal_done_flash = (now_wall < self._cal_done_flash_until)
                audio_speaking = bool(getattr(self.audio, "speaking", False)) if self.audio is not None else False
                live_line = getattr(self.audio, "last_line", None) if self.audio is not None else None
                live_line_at = getattr(self.audio, "last_line_at", 0.0) if self.audio is not None else 0.0
                spoken_msg = ""
                if live_line is not None and live_line_at >= self._spoken_at and (now_wall - live_line_at) < 3.4:
                    spoken_msg = getattr(live_line, "text", "") or ""
                elif self._spoken_text and (audio_speaking or (now_wall - self._spoken_at) < 3.2):
                    spoken_msg = self._spoken_text
                if spoken_msg:
                    title = spoken_msg
                live_info = {
                    "status": ana.status,
                    "phase": ana.phase.value if ana.phase else "REST",
                    "angle": round(float(m["abduction"]), 1) if m.get("abduction") is not None else None,
                    "lean": round(float(m["lean"]), 1) if m.get("lean") is not None else None,
                    "shrug_pct": round(float(m["shrug"]) * 100, 1) if m.get("shrug") is not None else None,
                    "calibrating": calibrating,
                    "cal_progress": round(float(cal_prog[0]) * 100) if cal_prog else 0,
                    "cal_remaining": round(float(cal_prog[1]), 1) if cal_prog else 0.0,
                    "alignment_ok": None if self.alignment is None else bool(self.alignment[0]),
                    "alignment_msg": "" if self.alignment is None else tr(self.alignment[1], self.language),
                    "title": title,
                    "subtitle": subtitle,
                    "willy_speaking": bool(audio_speaking or spoken_msg),
                    "warning": ana.cue.level == FeedbackLevel.WARNING,
                    "recorded_flash": recorded_flash,
                    "cal_done_flash": cal_done_flash,
                    "reps_done": len(reps),
                    "target_reps": FIXED_REPS,
                    "session_best": round(float(self.processor.session_best_deg), 1),
                    "reps": reps,
                }

            summary_cards = []
            if self.stage in ("summary", "rest"):
                for eid in EXERCISES_ORDER:
                    ex = get_exercise(eid)
                    rec = self.completed_records.get(eid)
                    prev = self.previous_bests.get(eid)
                    best_now = (rec.get("totals") or {}).get("best_peak_deg") if rec else None
                    delta = round(best_now - prev, 1) if (best_now is not None and prev is not None) else None
                    summary_cards.append({
                        "id": eid,
                        "name": ex.name(self.language),
                        "reps_done": (rec.get("totals") or {}).get("reps", 0) if rec else 0,
                        "best_now": best_now,
                        "previous_best": prev,
                        "delta": delta,
                        "reps": rec.get("reps", []) if rec else [],
                    })

            ex1_rec = self.completed_records.get("abduction")
            ex1_best = (ex1_rec.get("totals") or {}).get("best_peak_deg") if ex1_rec else None
            ex1_prev = self.previous_bests.get("abduction")
            ex1_summary = ({
                "best_now": ex1_best,
                "previous_best": ex1_prev,
                "delta": round(ex1_best - ex1_prev, 1) if (ex1_best is not None and ex1_prev is not None) else None,
            } if ex1_rec else None)

            return {
                "stage": self.stage,
                "language": self.language,
                "muted": self.muted,
                "mirror": self.mirror,
                "paused": self.paused,
                "loading_pose": self.loading_pose,
                "error": self.error,
                "camera_index": self.camera_index,
                "cameras": self.cameras,
                "patient": asdict(self.patient) if self.patient else None,
                "just_registered_code": self.just_registered_code,
                "pain_before": self.pain_before,
                "pain_after": self.pain_after,
                "high_pain_prompt": self.high_pain_prompt,
                "gentle_mode": self.gentle_mode,
                "willy_bubble": self._willy_stage_copy(),
                "ex1_record": ex1_summary,
                "exercise": {
                    "index": self.ex_index,
                    "total": len(EXERCISES_ORDER),
                    "id": ex_id,
                    "name": exercise.name(self.language),
                    "side_view": exercise.side_view,
                    "arm": arm,
                    "previous_best": prev_best,
                    "target_reps": FIXED_REPS,
                    "shoulder_hint": self._shoulder_hint(ex_id, arm),
                },
                "live": live_info,
                "summary": summary_cards,
                "history": history,
                "last_export_folder": self.last_export_folder,
            }

    def _willy_stage_copy(self) -> dict:
        """Localized speech bubble line for non-exercise stages so Willy always speaks on-screen."""
        fr = self.language == "fr"
        name = self.patient.name.split()[0] if self.patient else ""
        if self.stage == "pain":
            return {
                "title": (f"Bonjour {name} ! Comment va votre épaule ?" if fr else f"Hi {name}! How is your shoulder today?"),
                "subtitle": ("Choisissez votre posture (assis ou debout) et votre douleur ci-contre."
                             if fr else "Confirm whether you're sitting or standing and rate your pain."),
            }
        if self.stage == "pain_after":
            return {
                "title": ("Bravo, les deux exercices sont terminés !" if fr else "Nice work finishing both exercises!"),
                "subtitle": ("Indiquez comment se sent votre épaule maintenant." if fr else "Rate how your shoulder feels right now."),
            }
        if self.stage == "rest":
            return {
                "title": ("Sage décision — reposez votre épaule aujourd'hui." if fr else "Smart call — rest your shoulder today."),
                "subtitle": ("La sécurité passe avant tout. Revenez quand la douleur sera plus calme !"
                             if fr else "Safety comes first. Come back for gentle motion when it feels calmer."),
            }
        if self.stage == "preview":
            return {
                "title": ("Regardez le modèle 3D à gauche." if fr else "Watch the 3D demonstration on the left."),
                "subtitle": ("Prenez votre temps — tenez 1 s à votre maximum pour enregistrer."
                             if fr else "Go at your own pace — hold 1 s at your comfortable max to record."),
            }
        if self.stage == "summary":
            return {
                "title": (f"Super séance {name} ! Voici votre bilan." if fr else f"Great session, {name}! Here is your progress."),
                "subtitle": ("Vous pouvez exporter le rapport PDF ou refaire une évaluation."
                             if fr else "Export your PDF report anytime or redo an exercise."),
            }
        return {"title": "", "subtitle": ""}

    def _shoulder_hint(self, ex_id: str, arm: str) -> str:
        if ex_id != "flexion":
            return ("Levez le bras sur le côté à votre maximum, maintenez 1 s, puis redescendez."
                    if self.language == "fr"
                    else "Raise your arm sideways to your comfortable max, hold 1 s, then lower down.")
        if self.language == "fr":
            side = "DROITE (regardez à gauche)" if arm == "right" else "GAUCHE (regardez à droite)"
            return f"Pointez l'épaule {side} vers la caméra. Un léger angle vers l'écran fonctionne."
        side = "RIGHT (look left)" if arm == "right" else "LEFT (look right)"
        return f"Point your {side} shoulder toward the camera. Angling slightly toward the screen works."

    def _instruction_copy(self, ana: FrameAnalysis, calibrating: bool) -> tuple[str, str]:
        fr = self.language == "fr"
        if self.paused:
            return ("Séance en pause", "Appuyez sur Reprendre dès que vous êtes prêt.") if fr else ("Session paused", "Press Resume when you are ready.")
        if calibrating:
            code = ana.cue.code
            if code in (Cue.SIDE_ON, Cue.WRONG_SIDE):
                return ("Tournez-vous de profil", self._shoulder_hint("flexion", self.processor.arm)) if fr else ("Turn side-on", self._shoulder_hint("flexion", self.processor.arm))
            if code == Cue.CAL_LOWER_ARM:
                return ("Baissez le bras pour calibrer", "Gardez le bras relâché le long du corps 3 s.") if fr else ("Lower your arm to calibrate", "Let your arm hang relaxed at rest for 3 s.")
            if code == Cue.CAL_STRAIGHTEN:
                return ("Redressez votre dos", "Restez droit sans bouger pendant 3 s.") if fr else ("Straighten your torso", "Sit or stand tall still for 3 s.")
            if code in (Cue.SHOW_SIDE, Cue.CAL_SHOW_SHOULDERS, Cue.CAL_SHOW_SHOULDERS_REST, Cue.CAL_SHOULDERS_LOW_VISIBILITY):
                return ("Placez-vous dans le cadre", "Gardez vos épaules et votre coude bien visibles.") if fr else ("Step into frame", "Keep your shoulders and working elbow visible.")
            return ("Calibrage automatique…", "Gardez le bras relâché 3 secondes sans bouger.") if fr else ("Calibrating posture…", "Keep your arm relaxed still for 3 seconds.")
        if ana.cue.code == Cue.SIDE_ON:
            return ("Tournez-vous de côté", self._shoulder_hint("flexion", self.processor.arm)) if fr else ("Turn sideways", self._shoulder_hint("flexion", self.processor.arm))
        if ana.cue.code == Cue.WRONG_SIDE:
            return ("Mauvaise épaule face caméra", self._shoulder_hint("flexion", self.processor.arm)) if fr else ("Wrong shoulder facing camera", self._shoulder_hint("flexion", self.processor.arm))
        if ana.cue.level == FeedbackLevel.WARNING:
            return (ana.cue.message if fr else tr(ana.cue.message, "en"), "Corrigez doucement sans forcer.") if fr else (tr(ana.cue.message, "en"), "Adjust gently without forcing.")
        if ana.status == "REPOS REQUIS":
            return ("Ramenez le bras en bas", "Revenez au repos avant la répétition suivante.") if fr else ("Lower your arm to rest", "Return to rest before the next movement.")
        if ana.status in ("SUIVI PERDU", "POSITION A AJUSTER", "EPAULES PRETES"):
            return ("Replacez votre épaule et coude", "Assurez-vous que l'épaule et le coude restent visibles.") if fr else ("Adjust framing", "Keep your working shoulder and elbow in frame.")
        if ana.phase == ExercisePhase.HOLD:
            if ana.hold_seconds >= self.processor.config.timing.min_hold_time_sec:
                return ("Enregistré ! Redescendez", "Maximum enregistré — redescendez lentement.") if fr else ("Recorded! Lower smoothly", "Peak recorded — lower back slowly.")
            return ("Maintenez au sommet", "Gardez le bras stable 1 seconde pour enregistrer.") if fr else ("Hold your peak", "Hold steady briefly to record your max.")
        if ana.phase == ExercisePhase.RISING:
            return ("Montez à votre maximum", "Levez sans douleur jusqu'où vous pouvez.") if fr else ("Raise to your max", "Lift comfortably as high as feels safe.")
        if ana.phase == ExercisePhase.LOWERING:
            return ("Redescendez doucement", "Ramenez le bras au repos pour compter.") if fr else ("Lower slowly", "Bring your arm back down to complete the rep.")
        return ("Prêt — Levez quand vous voulez", "Montez à votre rythme puis maintenez au sommet.") if fr else ("Ready — Lift when ready", "Raise at your own pace and hold briefly at peak.")
