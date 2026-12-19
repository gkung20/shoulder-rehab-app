"""Stable rest calibration using the same frame clock for camera and video."""
from dataclasses import dataclass
import logging
import math
import time
from typing import Optional

from src.geometry import (Point2D, PoseLandmarkIndex as I, are_landmarks_visible, calculate_abduction_angle,
    calculate_shoulder_reference_angle, calculate_distance_2d, calculate_trunk_lean, side_trunk_length)
from src.cues import Cue, text as cue_text

# Side-on (camera beside the patient), the shoulders overlap: the trunk length of the side seen
# gives the scale instead, times the usual shoulder-width-to-trunk ratio, so the shrug threshold
# keeps its meaning.
SIDE_SCALE = .75

# Side-on, the landmarks of a still person jitter more than front-on (the hip and the elbow are
# inferred, not seen head-on): a lone frame past the limits is not a movement, a few in a row are,
# and the spread is judged without the extreme tenth of the frames (Phase 10.1, field test).
SIDE_STRAY_FRAMES = 3     # this many frames in a row past the rest limits restart the calibration
SIDE_TRIM = .1            # fraction of the frames ignored at each end when measuring the spread
SIDE_MAX_STD_DEG = 4.     # spread of the arm angle and of the trunk lean (front-on: 3)
SIDE_MAX_VARIANCE_RATIO = .08  # spread of the trunk length, relative (front-on: from the config)

LOGGER = logging.getLogger("mouvement.calibration")  # under "mouvement": it reaches the journal file


@dataclass
class CalibrationData:
    is_calibrated: bool = False
    arm: str = "right"
    baseline_ear_shoulder_dist: Optional[float] = None
    baseline_shoulder_width: float = 0.0  # the scale: shoulder width, or SIDE_SCALE x trunk length side-on
    baseline_rest_angle_deg: Optional[float] = None
    baseline_trunk_lean_deg: Optional[float] = None
    reference_mode: str = "shoulders"
    rest_angle_median_deg: Optional[float] = None  # the patient's own resting angle (median)


class CalibrationManager:
    def __init__(self, duration_sec=3.0, max_variance_ratio=0.05,
                 min_visibility=0.6, rest_threshold_deg=25.0, max_lean_deg=10.0, view="front"):
        self.view = view  # "front", or "side": the camera beside the patient (flexion)
        self.duration_sec = duration_sec
        self.max_variance_ratio = max_variance_ratio
        self.min_visibility = min_visibility
        self.rest_threshold_deg = rest_threshold_deg
        self.max_lean_deg = max_lean_deg
        self._is_calibrating = False
        self._active_arm = "right"
        self._stray = 0
        self._start_time: Optional[float] = None
        self._now = None
        self._explicit_clock = False
        self._samples = []
        self.calibrated_data = CalibrationData()
        self._set(Cue.CAL_REQUIRED)

    def _set(self, code, **values):
        """Status as a code (for Willy and the voice) plus its screen text."""
        self.status_code = code
        self.status_message = cue_text(code, **values)
        return self.status_message

    @property
    def is_calibrating(self):
        return self._is_calibrating

    def start(self, arm="right", timestamp_sec=None):
        if arm not in ("left", "right", "both"):
            raise ValueError("arm must be left, right or both")
        self._active_arm = arm
        self._is_calibrating = True
        self._explicit_clock = timestamp_sec is not None
        self._now = timestamp_sec if self._explicit_clock else time.perf_counter()
        self._start_time = self._now
        self._samples.clear()
        self._stray = 0
        # Previous baselines must never survive a failed recalibration or arm switch.
        self.calibrated_data = CalibrationData(arm=arm)
        self._set(Cue.CAL_SHOW_SIDE_REST if self.view == "side" else Cue.CAL_SHOW_SHOULDERS_REST)

    def get_progress(self):
        if not self._is_calibrating or self._start_time is None:
            return 0.0, 0.0
        now = self._now if self._explicit_clock else time.perf_counter()
        elapsed = max(0.0, now - self._start_time)
        return min(1.0, elapsed / self.duration_sec), max(0.0, self.duration_sec - elapsed)

    def _reject(self, code):
        self._samples.clear()
        self._stray = 0
        self._start_time = self._now
        return False, self._set(code)

    def refuse(self, code, timestamp_sec=None):
        """A frame the processor could not use, for this reason (side-on: turned, wrong side...)."""
        if not self._is_calibrating:
            return False, self.status_message
        self._now = timestamp_sec if timestamp_sec is not None else time.perf_counter()
        return self._reject(code)

    def update(self, landmarks, arm, timestamp_sec=None):
        if not self._is_calibrating:
            return False, self.status_message
        self._now = timestamp_sec if timestamp_sec is not None else time.perf_counter()
        if arm != self._active_arm:
            self.start(arm, timestamp_sec)
        if not landmarks or len(landmarks) < 33:
            return self._reject(Cue.SHOW_SIDE if self.view == "side" else Cue.CAL_SHOW_SHOULDERS)
        if self.view == "side":
            return self._update_side(landmarks, arm)
        sides = [(I.LEFT_SHOULDER, I.LEFT_HIP, I.LEFT_ELBOW, I.LEFT_EAR),
                 (I.RIGHT_SHOULDER, I.RIGHT_HIP, I.RIGHT_ELBOW, I.RIGHT_EAR)]
        if arm != "both":
            sides = [sides[0] if arm == "left" else sides[1]]
        sh, hip = sides[0][:2]
        required = [landmarks[i] for i in (I.LEFT_SHOULDER, I.RIGHT_SHOULDER)]
        if not are_landmarks_visible(required, self.min_visibility):
            return self._reject(Cue.CAL_SHOULDERS_LOW_VISIBILITY)
        width = calculate_distance_2d(landmarks[I.LEFT_SHOULDER], landmarks[I.RIGHT_SHOULDER])
        # Both arms: the ear distance is the mean of the two sides, and the arm that rests
        # higher is the one that must be at rest (its angle sets the patient's resting angle).
        ear_dists, angles = [], []
        for side_sh, _, side_el, side_ear in sides:
            if are_landmarks_visible([landmarks[side_ear]], self.min_visibility):
                distance = landmarks[side_sh].y - landmarks[side_ear].y
                ear_dists.append(distance if distance > 0 else None)
            else:
                ear_dists.append(None)
            if are_landmarks_visible([landmarks[side_el]], self.min_visibility):
                angles.append(calculate_shoulder_reference_angle(
                    landmarks[I.LEFT_SHOULDER], landmarks[I.RIGHT_SHOULDER], landmarks[side_sh], landmarks[side_el]))
            else:
                angles.append(None)
        ear_dist = None if None in ear_dists else sum(ear_dists) / len(ear_dists)
        angle = None if None in angles else max(angles)
        hips_visible = (are_landmarks_visible([landmarks[I.LEFT_HIP], landmarks[I.RIGHT_HIP]], self.min_visibility)
                        and calculate_distance_2d(landmarks[sh], landmarks[hip]) > .1)
        lean = calculate_trunk_lean(*(landmarks[i] for i in (I.LEFT_SHOULDER, I.RIGHT_SHOULDER, I.LEFT_HIP, I.RIGHT_HIP))) if hips_visible else None
        if width < 0.05:
            return self._reject(Cue.CAL_SHOULDERS_APART)
        if angle is not None and angle > self.rest_threshold_deg:
            return self._reject(Cue.CAL_LOWER_ARM)
        if lean is not None and lean > self.max_lean_deg:
            return self._reject(Cue.CAL_STRAIGHTEN)
        self._samples.append((ear_dist, width, angle, lean))
        progress, remaining = self.get_progress()
        self._set(Cue.CAL_HOLD_STILL, remaining=remaining)
        if progress >= 1.0:
            return self._finalize()
        return False, self.status_message

    def _update_side(self, landmarks, arm):
        """Side-on: shoulder, elbow and ear, plus hip when standing (optional when seated)."""
        sh, hip, el, ear = ((I.LEFT_SHOULDER, I.LEFT_HIP, I.LEFT_ELBOW, I.LEFT_EAR) if arm == "left"
                            else (I.RIGHT_SHOULDER, I.RIGHT_HIP, I.RIGHT_ELBOW, I.RIGHT_EAR))
        trunk, hip_ok = side_trunk_length(landmarks, arm, self.min_visibility)
        if trunk is None:
            return self._reject(Cue.SHOW_SIDE)
        ear_dist = None
        if are_landmarks_visible([landmarks[ear]], self.min_visibility) and landmarks[sh].y > landmarks[ear].y:
            ear_dist = landmarks[sh].y - landmarks[ear].y
        ref_hip = (landmarks[hip] if hip_ok
                   else Point2D(landmarks[sh].x, landmarks[sh].y + trunk, landmarks[sh].visibility))
        angle = (calculate_abduction_angle(landmarks[sh], ref_hip, landmarks[el])
                 if are_landmarks_visible([landmarks[el]], self.min_visibility) else None)
        # Without a visible hip (seated, hip below the desk) the reference is the vertical and the
        # trunk lean is not measured: None, never compared with max_lean_deg.
        lean = calculate_trunk_lean(landmarks[sh], landmarks[sh], landmarks[hip], landmarks[hip]) if hip_ok else None
        arm_up = angle is not None and angle > self.rest_threshold_deg
        leaning = lean is not None and lean > self.max_lean_deg
        if arm_up or leaning:
            self._stray += 1
            if self._stray >= SIDE_STRAY_FRAMES:
                LOGGER.info("Calibration de profil : %s (angle du bras %s, inclinaison %s)",
                            "bras leve" if arm_up else "buste penche",
                            "?" if angle is None else "%.1f" % angle,
                            "non mesuree" if lean is None else "%.1f" % lean)
                return self._reject(Cue.CAL_LOWER_ARM if arm_up else Cue.CAL_STRAIGHTEN)
            return False, self.status_message  # a lone frame: not kept, not a restart
        self._stray = 0
        self._samples.append((ear_dist, trunk * SIDE_SCALE, angle, lean))
        progress, remaining = self.get_progress()
        self._set(Cue.CAL_HOLD_STILL, remaining=remaining)
        if progress >= 1.0:
            return self._finalize()
        return False, self.status_message

    def _finalize(self):
        if len(self._samples) < 15:
            self._set(Cue.CAL_SAMPLES, count=len(self._samples))
            return False, self.status_message
        side = self.view == "side"
        means, stds = [], []
        for i in range(4):
            values = [s[i] for s in self._samples if s[i] is not None]
            complete = len(values) == len(self._samples)
            if complete and side:  # judge the spread without the extreme frames
                values = sorted(values)
                cut = int(len(values) * SIDE_TRIM)
                values = values[cut:len(values) - cut] or values
            mean = sum(values) / len(values) if complete else None
            means.append(mean)
            stds.append(math.sqrt(sum((v-mean)**2 for v in values) / len(values)) if complete else 0.)
        max_ratio = SIDE_MAX_VARIANCE_RATIO if side else self.max_variance_ratio
        max_std = SIDE_MAX_STD_DEG if side else 3
        if side:
            LOGGER.info("Calibration de profil : %d images, ecart-type tronc %.3f / angle %.1f / inclinaison %s "
                        "(limites %.2f / %.0f / %.0f)%s", len(self._samples), stds[1] / means[1], stds[2],
                        "non mesuree" if means[3] is None else "%.1f" % stds[3], max_ratio, max_std, max_std,
                        "" if means[3] is not None else " ; hanche non vue : reference verticale")
        if means[0] is not None and stds[0] / means[1] > max_ratio:
            means[0] = None  # An unstable optional ear disables shrug; it cannot block startup.
        if (stds[1] / means[1] > max_ratio or stds[2] > max_std or stds[3] > max_std):
            return self._reject(Cue.CAL_MOVED)
        mode = "torso" if means[3] is not None else ("vertical" if self.view == "side" else "shoulders")
        angles = sorted(sample[2] for sample in self._samples if sample[2] is not None)
        median = angles[len(angles) // 2] if len(angles) % 2 else (sum(angles[len(angles) // 2 - 1:len(angles) // 2 + 1]) / 2 if angles else None)
        self.calibrated_data = CalibrationData(True, self._active_arm, *means, reference_mode=mode,
                                               rest_angle_median_deg=median)
        self._is_calibrating = False
        self._set(Cue.CAL_DONE_TIGHT if mode == "shoulders" else Cue.CAL_DONE)
        return True, self.status_message
