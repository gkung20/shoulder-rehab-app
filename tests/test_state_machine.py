"""Unit tests for src/state_machine.py on synthetic angle trajectories."""

import math

import pytest
from src.state_machine import PROGRESSIVE_MIN_EXCURSION_DEG, ExercisePhase, RepetitionMetrics, RepetitionStateMachine


def test_clean_single_repetition():
    """Verify standard single repetition through REST -> RISING -> HOLD -> LOWERING -> REST."""
    sm = RepetitionStateMachine(
        rest_threshold_deg=25.0,
        rising_start_deg=32.0,
        target_min_deg=80.0,
        target_max_deg=100.0,
        min_hold_time_sec=0.5,
        arm="right",
    )

    t = 0.0
    dt = 0.1  # 10 Hz synthetic simulation step

    # 1. At Rest (10 deg for 1 second)
    for _ in range(10):
        rep = sm.update(current_angle=10.0, timestamp_sec=t)
        assert rep is None
        assert sm.current_phase == ExercisePhase.REST
        t += dt

    # 2. Concentric Raising Phase (10 deg -> 85 deg over 2.0 seconds)
    # Start of rising triggers when passing 32 deg
    for angle in [20.0, 30.0, 35.0, 50.0, 65.0, 80.0]:
        rep = sm.update(current_angle=angle, timestamp_sec=t)
        assert rep is None
        t += dt
    assert sm.current_phase == ExercisePhase.HOLD

    # 3. Hold Phase (85 deg for 1.0 second)
    for _ in range(10):
        rep = sm.update(current_angle=85.0, timestamp_sec=t)
        assert rep is None
        assert sm.current_phase == ExercisePhase.HOLD
        t += dt

    # 4. Eccentric Lowering Phase (85 deg -> 15 deg over 2.0 seconds)
    # Drops below 75 deg (80 - 5 hysteresis) -> enters LOWERING
    for angle in [74.0, 60.0, 45.0, 30.0]:
        rep = sm.update(current_angle=angle, timestamp_sec=t)
        assert rep is None
        assert sm.current_phase == ExercisePhase.LOWERING
        t += dt

    # Final frame: arm drops to 15 deg (<= rest_threshold_deg 25.0)
    rep = sm.update(current_angle=15.0, timestamp_sec=t)
    assert rep is not None
    assert isinstance(rep, RepetitionMetrics)
    assert rep.rep_index == 1
    assert rep.arm == "right"
    assert rep.target_reached is True
    assert pytest.approx(rep.peak_abduction_deg, abs=1e-1) == 85.0
    assert rep.hold_duration_sec > 0.8
    assert sm.rep_count == 1
    assert sm.current_phase == ExercisePhase.REST


def test_hysteresis_prevents_jitter_trigger():
    """Verify micro-fluctuations near thresholds do not cause rapid state toggling."""
    sm = RepetitionStateMachine(
        rest_threshold_deg=25.0,
        rising_start_deg=32.0,
        target_min_deg=80.0,
    )

    t = 0.0
    # Jitter around 28-30 deg (above rest 25, below rising 32)
    for angle in [26.0, 30.0, 27.0, 31.0, 29.0]:
        sm.update(current_angle=angle, timestamp_sec=t)
        # Should stay in REST because it never crossed rising_start_deg (32.0)
        assert sm.current_phase == ExercisePhase.REST
        t += 0.1

    # Now cross into RISING
    sm.update(current_angle=33.0, timestamp_sec=t)
    assert sm.current_phase == ExercisePhase.RISING
    t += 0.1

    # Jitter down to 28.0 deg (below rising start 32, but above rest 25)
    sm.update(current_angle=28.0, timestamp_sec=t)
    # Must remain in RISING due to hysteresis!
    assert sm.current_phase == ExercisePhase.RISING


def test_aborted_incomplete_repetition():
    """Record an incomplete attempt so low range is not silently excluded from results."""
    sm = RepetitionStateMachine(
        rest_threshold_deg=25.0,
        rising_start_deg=32.0,
        target_min_deg=80.0,
    )

    t = 0.0
    sm.update(10.0, timestamp_sec=t)
    t += 0.5

    # Rise to 55 deg
    sm.update(35.0, timestamp_sec=t)
    t += 0.5
    sm.update(55.0, timestamp_sec=t)
    assert sm.current_phase == ExercisePhase.RISING
    t += 0.5

    # Drop back down to rest (15 deg) without reaching 80 deg
    rep = sm.update(15.0, timestamp_sec=t)
    assert rep is not None
    assert rep.target_reached is False
    assert sm.rep_count == 1
    assert sm.current_phase == ExercisePhase.REST


def test_consecutive_three_repetitions():
    """Verify multiple back-to-back repetitions."""
    sm = RepetitionStateMachine()
    t = 0.0

    def do_rep():
        nonlocal t
        # Rest
        sm.update(10.0, t); t += 0.5
        # Rise
        sm.update(40.0, t); t += 0.5
        sm.update(85.0, t); t += 0.5
        # Hold
        sm.update(88.0, t); t += 1.0
        # Lower
        sm.update(50.0, t); t += 0.5
        result = sm.update(15.0, t); t += 0.5
        return result

    r1 = do_rep()
    assert r1 is not None and r1.rep_index == 1
    r2 = do_rep()
    assert r2 is not None and r2.rep_index == 2
    r3 = do_rep()
    assert r3 is not None and r3.rep_index == 3

    assert sm.rep_count == 3


def test_telemetry_captures_compensatory_extrema():
    """Verify maximum trunk lean, shrug, and minimum elbow angle are preserved in metrics."""
    sm = RepetitionStateMachine()
    t = 0.0

    sm.update(current_angle=10.0, timestamp_sec=t, current_lean=2.0, current_shrug=0.02, current_elbow=178.0)
    t += 0.5

    # Raising with compensatory shrug and lean and forward drift
    sm.update(current_angle=40.0, timestamp_sec=t, current_lean=12.5, current_shrug=0.18, current_elbow=160.0, current_drift=28.5)
    t += 0.5

    # Apex: elbow bends to 142 deg
    sm.update(current_angle=88.0, timestamp_sec=t, current_lean=14.0, current_shrug=0.15, current_elbow=142.0, current_drift=15.0)
    t += 1.0

    # Lowering
    sm.update(current_angle=50.0, timestamp_sec=t, current_lean=5.0, current_shrug=0.05, current_elbow=170.0, current_drift=8.0)
    t += 0.5

    # Return to rest
    final_rep = sm.update(current_angle=15.0, timestamp_sec=t, current_lean=1.0, current_shrug=0.01, current_elbow=175.0, current_drift=0.0)

    assert final_rep is not None
    assert pytest.approx(final_rep.max_trunk_lean_deg, abs=1e-1) == 14.0
    assert pytest.approx(final_rep.max_shrug_ratio, abs=1e-3) == 0.18
    assert pytest.approx(final_rep.min_elbow_angle_deg, abs=1e-1) == 142.0
    assert pytest.approx(final_rep.max_drift_deg, abs=1e-1) == 28.5


# ------------------------------------------------------------------ a gesture is not always a repetition

def gesture(machine, peak, seconds, start=0.):
    """Rest, a straight rise to `peak`, a straight descent, rest: the movement lasts `seconds`."""
    steps = 20
    frames = [(0., start), (0., start + .1)]
    for i in range(1, steps + 1):
        frames.append((peak * i / steps, start + .1 + seconds / 2 * i / steps))
    for i in range(1, steps + 1):
        frames.append((peak * (1 - i / steps), start + .1 + seconds / 2 + seconds / 2 * i / steps))
    frames.append((0., start + seconds + .3))
    done = [machine.update(angle, t) for angle, t in frames]
    return [d for d in done if d]


def test_a_small_wave_of_the_arm_is_not_a_repetition(caplog):
    import logging
    machine = RepetitionStateMachine()
    with caplog.at_level(logging.INFO, logger="mouvement"):
        assert gesture(machine, 40., 3.) == []  # crosses the rising threshold (32) and comes back
    assert machine.rep_count == 0 and machine.ignored_gestures == 1
    assert machine.current_phase == ExercisePhase.REST
    assert "Geste ignore" in caplog.text and "pic 40" in caplog.text


def test_a_flick_is_not_a_repetition_however_high_it_goes():
    machine = RepetitionStateMachine()
    assert gesture(machine, 85., .6) == []
    assert machine.rep_count == 0 and machine.ignored_gestures == 1


def test_a_patient_who_cannot_reach_the_target_still_counts_an_honest_attempt():
    machine = RepetitionStateMachine()  # thresholds 25 / 32 / 80: a gesture needs to peak at 51 degrees
    assert machine.min_attempt_peak_deg == pytest.approx(51.2)
    reps = gesture(machine, 60., 3.)
    assert len(reps) == 1 and not reps[0].target_reached  # counted, and judged "range too small" later
    # The plan's own thresholds set the minimum: a stiff shoulder with a target of 50 counts 42 degrees.
    stiff = RepetitionStateMachine(rest_threshold_deg=20., rising_start_deg=27., target_min_deg=50., target_max_deg=70.)
    assert len(gesture(stiff, 42., 3.)) == 1


def test_ignored_gestures_do_not_take_a_number():
    machine = RepetitionStateMachine()
    gesture(machine, 35., 3.)
    gesture(machine, 85., .5, start=10.)
    reps = gesture(machine, 90., 4., start=20.)
    assert len(reps) == 1 and reps[0].rep_index == 1
    assert machine.rep_count == 1 and machine.ignored_gestures == 2
    machine.reset_all()
    assert machine.ignored_gestures == 0


# ------------------------------------------- the same filter with a progressive range of motion (merge)
# Zakaria's progressive mode has no target: the patient's own maximum is the goal and the thresholds
# follow the calibrated rest (a 6 degree resting arm gives rest 14 / rise 19, see
# SessionProcessor._adapt_rest). Marwane's filter must not throw away a stiff shoulder's honest
# repetitions there, and must still ignore flicks and small waves in both modes.

def progressive_machine():
    return RepetitionStateMachine(rest_threshold_deg=14., rising_start_deg=19., progressive_rom=True)


def held_gesture(machine, peak, start=0., hold_sec=.7, fps=30):
    """Rest, a 1.2 s rise to `peak`, a steady hold there, a 1 s descent, rest."""
    angles = ([peak * i / 36 for i in range(37)] + [peak] * round(hold_sec * fps)
              + [peak * (1 - i / 30) for i in range(1, 31)] + [0.])
    done = [machine.update(angle, start + i / fps) for i, angle in enumerate(angles)]
    return [d for d in done if d]


def wave(machine, low, high, seconds, start=0., fps=30, hz=2.):
    """Rest, then the arm waving between `low` and `high` degrees for `seconds`, then rest."""
    middle, half = (low + high) / 2, (high - low) / 2
    angles = [0., low] + [middle - half * math.cos(2 * math.pi * hz * i / fps) for i in range(round(seconds * fps))]
    angles += [low, 0.]
    done = [machine.update(angle, start + i / fps) for i, angle in enumerate(angles)]
    return [d for d in done if d]


def test_progressive_rom_counts_a_stiff_shoulder_that_holds_at_its_own_max():
    machine = progressive_machine()
    reps = held_gesture(machine, 30.)  # a post-accident shoulder: 30 degrees, held
    assert len(reps) == 1 and machine.ignored_gestures == 0
    assert reps[0].target_reached and reps[0].hold_duration_sec >= .5
    assert reps[0].peak_abduction_deg == pytest.approx(30.)
    # The same held 30 degrees does not even start a repetition with the normal thresholds, and a
    # held 45 is below the normal minimum attempt (51 degrees): normal mode is unchanged.
    normal = RepetitionStateMachine()
    assert held_gesture(normal, 30.) == [] and normal.ignored_gestures == 0
    assert held_gesture(normal, 45., start=10.) == [] and normal.ignored_gestures == 1


def test_progressive_rom_counts_an_unheld_attempt_that_goes_a_fair_way_up():
    machine = progressive_machine()
    assert machine.min_attempt_peak_deg == pytest.approx(19. + PROGRESSIVE_MIN_EXCURSION_DEG)
    reps = gesture(machine, 40., 3.)  # straight up and down, no hold: counted, the rules judge the hold
    assert len(reps) == 1 and reps[0].rep_index == 1


def test_progressive_rom_still_ignores_flicks_and_small_waves(caplog):
    import logging
    machine = progressive_machine()
    assert gesture(machine, 85., .6) == []                   # a flick: too short, however high
    assert wave(machine, 20., 27., 2., start=10.) == []      # waving low, never steady at a maximum
    assert machine.rep_count == 0 and machine.ignored_gestures == 2
    with caplog.at_level(logging.INFO, logger="mouvement"):
        wave(machine, 20., 26., 2., start=20.)
    assert "Geste ignore" in caplog.text and "maintien au maximum" in caplog.text
    reps = held_gesture(machine, 28., start=30.)             # the same height, held: the patient's max
    assert len(reps) == 1 and reps[0].rep_index == 1


def test_a_flick_and_a_small_wave_are_ignored_in_normal_mode_too():
    machine = RepetitionStateMachine()
    assert gesture(machine, 85., .6) == []
    assert wave(machine, 35., 45., 2., start=10.) == []
    assert machine.rep_count == 0 and machine.ignored_gestures == 2
