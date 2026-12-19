"""The merge of Marwane's and Zakaria's branches: where the two met (see MERGE_NOTES.md)."""
import logging

import pytest

from src.config import ExerciseConfig
from src.geometry import PoseLandmarkIndex as I
from src.rules_engine import ERR_INSUFFICIENT_ROM, ERR_OVERSHOOT_ROM, RulesEngine
from src.state_machine import RepetitionMetrics, RepetitionStateMachine
from src.synthetic_pose import side_body
from tests.test_flexion import REST, feed, flexion_processor, one_rep, with_point

FPS = 30


def trace(*segments):
    """Angles at 30 frames a second from (start, end, seconds) segments."""
    angles = []
    for start, end, seconds in segments:
        n = max(1, round(seconds * FPS))
        angles += [start + (end - start) * (i + 1) / n for i in range(n)]
    return angles


def play(progressive, angles):
    """A patient resting at 8 deg after calibration: rest 14, rise 19 (what _adapt_rest gives)."""
    machine = RepetitionStateMachine(rest_threshold_deg=14., rising_start_deg=19., target_min_deg=80.,
                                     target_max_deg=100., min_hold_time_sec=.5, progressive_rom=progressive)
    reps = [rep for i, angle in enumerate(angles) if (rep := machine.update(angle, i / FPS))]
    return reps, machine.ignored_gestures


STIFF_LIFT = trace((8, 8, .5), (8, 30, 1.), (30, 30, 1.), (30, 8, 1.), (8, 8, .3))  # 30 deg, held
WAVE = trace((8, 8, .5), (8, 45, .8), (45, 8, .8), (8, 8, .3))                      # up and down, no hold
FLICK = trace((8, 8, .5), (8, 60, .25), (60, 8, .25), (8, 8, .3))                   # half a second


# ------------------------------------------------------------------ trap 1: gesture filter x progressive ROM


def test_progressive_mode_counts_a_stiff_shoulder_held_at_30_degrees():
    reps, ignored = play(True, STIFF_LIFT)
    assert len(reps) == 1 and ignored == 0
    assert reps[0].peak_abduction_deg == pytest.approx(30, abs=.5) and reps[0].target_reached


def test_normal_mode_keeps_marwanes_rule_for_the_same_lift():
    """With a target of 80 deg, a 30 deg lift is below 40 % of the way to it: not an attempt."""
    reps, ignored = play(False, STIFF_LIFT)
    assert reps == [] and ignored == 1


def test_progressive_mode_ignores_a_wave_without_a_hold_at_the_top(caplog):
    with caplog.at_level(logging.INFO, logger="mouvement.reps"):
        reps, ignored = play(True, WAVE)
    assert reps == [] and ignored == 1
    assert "sans maintien au sommet" in caplog.text
    reps, ignored = play(False, WAVE)  # normal mode: high and long enough, an (incomplete) attempt
    assert len(reps) == 1 and ignored == 0


@pytest.mark.parametrize("progressive", [True, False])
def test_a_half_second_flick_is_ignored_in_both_modes(progressive):
    assert play(progressive, FLICK) == ([], 1)


def test_the_attempt_threshold_follows_the_mode():
    normal = RepetitionStateMachine(14., 19., 80., 100.)
    progressive = RepetitionStateMachine(14., 19., 80., 100., progressive_rom=True)
    assert normal.min_attempt_peak_deg == pytest.approx(19 + .4 * (80 - 19))
    assert progressive.min_attempt_peak_deg == pytest.approx(24)


# ------------------------------------------------------------------ trap 8: the physio's upper target


def test_the_upper_target_is_reported_only_with_a_fixed_target():
    config = ExerciseConfig.from_yaml()
    rep = RepetitionMetrics(rep_index=1, arm="right", peak_abduction_deg=config.abduction.target_max_deg + 20,
                            target_reached=True, concentric_duration_sec=2.5, hold_duration_sec=1.,
                            eccentric_duration_sec=2.5, total_duration_sec=6., max_trunk_lean_deg=0.,
                            max_shrug_ratio=0., min_elbow_angle_deg=175.)
    fixed = {e.category for e in RulesEngine(config).evaluate_repetition(rep).errors}
    free = {e.category for e in RulesEngine(config, progressive_rom=True).evaluate_repetition(rep).errors}
    assert ERR_OVERSHOOT_ROM in fixed
    assert ERR_OVERSHOOT_ROM not in free and ERR_INSUFFICIENT_ROM not in free


# ------------------------------------------------------------------ trap 2: side-on without the hip


def hip_hidden(angles):
    return [with_point(side_body(angle), I.RIGHT_HIP, visibility=.1) for angle in angles]


@pytest.mark.parametrize("seated, status, words", [
    (True, "CORRECT", "assis: verticale utilisee"),
    (False, "INDETERMINE", "hanche non vue : verticale utilisee (inclinaison non mesuree)"),
])
def test_one_mechanism_without_the_hip_seated_or_standing(seated, status, words, caplog):
    """Zakaria's trunk estimate and vertical reference; Marwane's diagnostic and journal line.
    Standing, a forward lean adds to the angle and cannot be seen: the rep is not confirmed."""
    with caplog.at_level(logging.INFO, logger="mouvement.reps"):
        frames = feed(flexion_processor(seated=seated), hip_hidden(REST + one_rep()))
    evaluations = [f.new_evaluation for f in frames if f.new_evaluation]
    assert len(evaluations) == 1 and evaluations[0].status_label == status
    assert evaluations[0].metrics.angle_reference == "vertical"
    assert evaluations[0].metrics.peak_abduction_deg == pytest.approx(95, abs=2)
    assert words in frames[-1].diagnostic and frames[-1].metrics.get("lean") is None
    assert "tronc ?" in caplog.text and "reference vertical" in caplog.text  # never a made-up 0


def test_the_hip_lost_after_calibration_locks_the_vertical_and_stops_the_lean():
    processor = flexion_processor(seated=True)
    feed(processor, [side_body(0.) for _ in REST])
    assert processor.calibrator.calibrated_data.reference_mode == "torso"
    frames = feed(processor, hip_hidden([0.] * 3 + one_rep()), start=2.)
    assert processor.calibrator.calibrated_data.reference_mode == "vertical"
    assert all(f.angle_reference == "vertical" for f in frames)
    frames += feed(processor, [side_body(0.) for _ in range(3)], start=60.)  # the hip is back: the lock stays (one way)
    assert frames[-1].angle_reference == "vertical" and "verticale utilisee" in frames[-1].diagnostic


# ------------------------------------------------------------------ trap 3: side-on calibration jitter


def test_side_calibration_without_the_hip_keeps_the_jitter_tolerance():
    angles = [0.] * 40
    angles[10], angles[20] = 40., 38.  # lone stray frames: neither a restart nor a refusal
    processor = flexion_processor(seated=True)
    feed(processor, hip_hidden(angles))
    data = processor.calibrator.calibrated_data
    assert data.is_calibrated and data.reference_mode == "vertical"
    moving = flexion_processor(seated=True)
    frames = feed(moving, hip_hidden([0.] * 5 + [75.] * 5))  # a real movement is still refused
    assert frames[-1].cue.code.name == "CAL_LOWER_ARM" and not moving.calibrator.calibrated_data.is_calibrated
