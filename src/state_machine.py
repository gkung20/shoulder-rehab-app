"""Repetition finite state machine with hysteresis for active shoulder abduction.

Models the concentric (raising), isometric (hold), and eccentric (lowering)
phases of rehabilitation exercises while preventing jitter from triggering false repetitions.
"""

from dataclasses import dataclass, field
from enum import Enum
import logging
import math
from typing import Optional, Tuple

from src.geometry import calculate_trajectory_smoothness

# A gesture is an exercise attempt, and counts, only when it goes a fair way up and lasts. Anything
# less (scratching, waving, adjusting the camera) crosses the rising threshold and comes back, but is
# not a repetition: it is ignored, not counted and not judged. A patient who cannot reach the target
# still counts: the minimum peak follows the plan's own thresholds (default 32 -> 80: 51 degrees).
ATTEMPT_PEAK_SHARE = .4   # of the way from the rising threshold to the minimum target
ATTEMPT_MIN_SEC = 1.0     # total time of the movement (rise + hold + descent), in both modes
# Progressive range of motion has no target: the patient's own maximum is the goal, and the rising
# threshold follows their calibrated rest (rest + 6, rise = rest + 5, from 19 degrees). There a gesture
# is an attempt when it holds at its own maximum (the protocol's "hold at your max", however small the
# range: a stiff shoulder peaking at 30 degrees counts), or when it rises this far above the rising
# threshold without the hold (counted, and judged "hold too short" afterwards). A placeholder like
# the other thresholds: to be confirmed with the physiotherapist.
PROGRESSIVE_MIN_EXCURSION_DEG = 10.

LOGGER = logging.getLogger("mouvement.reps")  # under "mouvement": it reaches the journal file


class ExercisePhase(str, Enum):
    """Phases of an active shoulder abduction repetition."""
    REST = "REST"            # Arm hanging down in neutral rest position
    RISING = "RISING"        # Concentric phase: arm raising laterally
    HOLD = "HOLD"            # Isometric phase: arm sustained at target abduction
    LOWERING = "LOWERING"    # Eccentric phase: arm returning down under control


@dataclass
class RepetitionMetrics:
    """Detailed biomechanical telemetry captured for a completed repetition."""
    rep_index: int
    arm: str
    peak_abduction_deg: float
    target_reached: bool
    concentric_duration_sec: float
    hold_duration_sec: float
    eccentric_duration_sec: float
    total_duration_sec: float
    max_trunk_lean_deg: float
    max_shrug_ratio: float
    min_elbow_angle_deg: float
    max_drift_deg: Optional[float] = 0.0  # None when the view cannot see drift (side-on)
    fluidity_score_pct: Optional[float] = None
    missing_metrics: Tuple[str, ...] = ()
    session_id: str = ""
    config_snapshot: dict = field(default_factory=dict)
    calibration_snapshot: dict = field(default_factory=dict)
    angle_reference: str = "torso"
    # Both-arm exercises (the counted angle is the lower arm's): each arm's peak and the
    # largest difference between the arms during the movement.
    peaks: dict = field(default_factory=dict)
    max_asymmetry_deg: Optional[float] = None
    elbow_measured: bool = True


class RepetitionStateMachine:
    """Hysteresis counts attempts; timing uses only observed, valid frame intervals."""

    def __init__(self, rest_threshold_deg=25.0, rising_start_deg=32.0,
                 target_min_deg=80.0, target_max_deg=100.0,
                 min_hold_time_sec=0.5, arm="right", progressive_rom=False):
        if not 0 <= rest_threshold_deg < rising_start_deg < target_min_deg <= target_max_deg <= 180:
            raise ValueError("Invalid repetition thresholds")
        self.rest_threshold_deg = rest_threshold_deg
        self.rising_start_deg = rising_start_deg
        self.target_min_deg = target_min_deg
        self.target_max_deg = target_max_deg
        self.min_hold_time_sec = min_hold_time_sec
        self.arm = arm
        self.progressive_rom = progressive_rom
        # Measures the camera view cannot see at all (side-on: "derive 3D"): never counted missing.
        self.unmeasured = frozenset()
        self.completed_reps = []
        self.ignored_gestures = 0
        self._rep_counter = 0
        self.reset_current_rep()

    @property
    def min_attempt_peak_deg(self):
        """The lowest peak of a gesture that counts as an attempt (progressive range of motion:
        without holding at its maximum; a held gesture counts at any peak)."""
        if self.progressive_rom:
            return self.rising_start_deg + PROGRESSIVE_MIN_EXCURSION_DEG
        return self.rising_start_deg + ATTEMPT_PEAK_SHARE * (self.target_min_deg - self.rising_start_deg)

    def _is_attempt(self, total_sec):
        """Whether the gesture that just ended is an exercise attempt (see ATTEMPT_* above)."""
        if total_sec < ATTEMPT_MIN_SEC:
            return False
        if self.progressive_rom and self._held_at_max:
            return True
        return self._current_peak_angle >= self.min_attempt_peak_deg

    @property
    def rep_count(self):
        return len(self.completed_reps)

    @property
    def hold_duration_sec(self):
        return self._durations[ExercisePhase.HOLD]

    def reset_current_rep(self):
        self.current_phase = ExercisePhase.REST
        self._durations = {p: 0.0 for p in ExercisePhase}
        self._last_timestamp = None
        self._last_angle = None
        self._current_peak_angle = 0.0
        self._max_lean = 0.0
        self._max_shrug = 0.0
        self._min_elbow = 180.0
        self._elbow_seen = False
        self._max_drift = 0.0
        self._trajectory_times = []
        self._trajectory_angles = []
        self._recent_angles = []
        self._held_at_max = False  # progressive range of motion: the hold at the patient's max was seen
        self._missing = set()

    def reset_all(self):
        self.reset_current_rep()
        self.completed_reps.clear()
        self.ignored_gestures = 0
        self._rep_counter = 0

    def set_arm(self, arm):
        if arm not in ("left", "right", "both"):
            raise ValueError("arm must be left, right or both")
        self.arm = arm
        self.reset_current_rep()

    def pause(self):
        if self.current_phase != ExercisePhase.REST:
            self._missing.add("suivi interrompu")
        self._last_timestamp = None
        self._last_angle = None

    def update(self, current_angle, timestamp_sec, current_lean=None,
               current_shrug=None, current_elbow=None, current_drift=None,
               missing_metrics=()):
        if current_angle is None or not math.isfinite(current_angle):
            self.pause()
            return None
        if not math.isfinite(timestamp_sec):
            raise ValueError("Timestamp must be finite")
        if self._last_timestamp is not None and timestamp_sec <= self._last_timestamp:
            raise ValueError("Timestamps must strictly increase")
        phase = self.current_phase
        if phase == ExercisePhase.REST:
            if current_angle < self.rising_start_deg:
                return None
            self.current_phase = ExercisePhase.RISING
            phase = ExercisePhase.RISING
        elif self._last_timestamp is not None:
            dt = timestamp_sec - self._last_timestamp
            timed_phase = phase
            if phase == ExercisePhase.RISING and current_angle < self._current_peak_angle - 5:
                self.current_phase = ExercisePhase.LOWERING
                timed_phase = ExercisePhase.LOWERING
            # Hysteresis controls state transitions, but only sustained hold earns hold time.
            if phase == ExercisePhase.HOLD:
                if self.progressive_rom:
                    in_hold_band = (
                        self._last_angle is not None and
                        current_angle >= self._current_peak_angle - 6.0 and
                        self._last_angle >= self._current_peak_angle - 6.0
                    )
                    if not in_hold_band:
                        timed_phase = ExercisePhase.LOWERING
                elif not (
                    self._last_angle is not None and
                    self.target_min_deg <= self._last_angle <= self.target_max_deg and
                    self.target_min_deg <= current_angle <= self.target_max_deg
                ):
                    timed_phase = ExercisePhase.LOWERING if current_angle < self.target_min_deg else ExercisePhase.RISING
            self._durations[timed_phase] += dt
        self._last_timestamp = timestamp_sec
        self._last_angle = current_angle
        self._current_peak_angle = max(self._current_peak_angle, current_angle)
        self._trajectory_times.append(timestamp_sec)
        self._trajectory_angles.append(current_angle)
        self._missing.update(missing_metrics)
        for value, label in ((current_lean, "tronc"), (current_shrug, "epaule"),
                             (current_elbow, "coude"), (current_drift, "derive 3D")):
            if (value is None or not math.isfinite(value)) and label not in self.unmeasured:
                self._missing.add(label)
        if current_lean is not None:
            self._max_lean = max(self._max_lean, current_lean)
        if current_shrug is not None:
            self._max_shrug = max(self._max_shrug, current_shrug)
        if current_elbow is not None:
            self._elbow_seen = True
            self._min_elbow = min(self._min_elbow, current_elbow)
        if current_drift is not None:
            self._max_drift = max(self._max_drift, current_drift)

        hold_window = max(0.45, self.min_hold_time_sec)
        self._recent_angles.append((timestamp_sec, current_angle))
        while len(self._recent_angles) > 2 and timestamp_sec - self._recent_angles[0][0] > hold_window + 0.15:
            self._recent_angles.pop(0)

        if current_angle <= self.rest_threshold_deg:
            return self._complete()
        if self.progressive_rom:
            # Progressive free-ROM rehab: holding steady at any pain-free peak marks the patient's max.
            if self.current_phase == ExercisePhase.RISING and len(self._recent_angles) >= 2:
                span = timestamp_sec - self._recent_angles[0][0]
                angles_win = [a for _, a in self._recent_angles]
                if span >= hold_window and (max(angles_win) - min(angles_win)) <= 5.5 and current_angle >= self._current_peak_angle - 5.5:
                    self.current_phase = ExercisePhase.HOLD
                    self._held_at_max = True
                    self._durations[ExercisePhase.HOLD] = max(self._durations[ExercisePhase.HOLD], self.min_hold_time_sec)
            elif self.current_phase == ExercisePhase.HOLD and current_angle < self._current_peak_angle - 6.0:
                self.current_phase = ExercisePhase.LOWERING
            elif self.current_phase == ExercisePhase.LOWERING and current_angle >= self._current_peak_angle - 4.0:
                self.current_phase = ExercisePhase.HOLD
        else:
            if self.current_phase == ExercisePhase.RISING and current_angle >= self.target_min_deg:
                self.current_phase = ExercisePhase.HOLD
            elif self.current_phase == ExercisePhase.HOLD and current_angle < self.target_min_deg - 5:
                self.current_phase = ExercisePhase.LOWERING
            elif self.current_phase == ExercisePhase.LOWERING and current_angle >= self.target_min_deg:
                self.current_phase = ExercisePhase.HOLD
        return None

    def _complete(self):
        total = sum(self._durations.values())
        if not self._is_attempt(total):
            self.ignored_gestures += 1
            LOGGER.info("Geste ignore (pas une repetition) : pic %.0f deg (minimum %.0f%s), duree %.1f s (minimum %.1f)",
                        self._current_peak_angle, self.min_attempt_peak_deg,
                        ", ou maintien au maximum" if self.progressive_rom else "", total, ATTEMPT_MIN_SEC)
            self.reset_current_rep()
            return None
        self._rep_counter += 1
        fluidity = None
        if (len(self._trajectory_times) >= 5 and
                self._trajectory_times[-1] - self._trajectory_times[0] > 0.15 and
                "suivi interrompu" not in self._missing):
            _, fluidity = calculate_trajectory_smoothness(self._trajectory_times, self._trajectory_angles)
        target_reached = (
            (self._durations[ExercisePhase.HOLD] >= self.min_hold_time_sec or self._current_peak_angle >= self.rising_start_deg)
            if self.progressive_rom else self._current_peak_angle >= self.target_min_deg
        )
        record = RepetitionMetrics(
            rep_index=self._rep_counter, arm=self.arm,
            peak_abduction_deg=self._current_peak_angle,
            target_reached=target_reached,
            concentric_duration_sec=self._durations[ExercisePhase.RISING],
            hold_duration_sec=self._durations[ExercisePhase.HOLD],
            eccentric_duration_sec=self._durations[ExercisePhase.LOWERING],
            total_duration_sec=sum(self._durations.values()),
            max_trunk_lean_deg=self._max_lean, max_shrug_ratio=self._max_shrug,
            min_elbow_angle_deg=self._min_elbow,
            max_drift_deg=None if "derive 3D" in self.unmeasured else self._max_drift,
            fluidity_score_pct=fluidity, missing_metrics=tuple(sorted(self._missing)),
            elbow_measured=self._elbow_seen,
        )
        self.completed_reps.append(record)
        self.reset_current_rep()
        return record
