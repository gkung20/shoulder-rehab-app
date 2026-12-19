"""Unit tests for src/state_machine.py on synthetic angle trajectories."""

import pytest
from src.state_machine import ExercisePhase, RepetitionStateMachine, RepetitionMetrics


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


# ------------------------------------------------------------------ the same filter in progressive mode (web studio)

def held_gesture(machine, peak, rise_sec, hold_sec, fall_sec, start=0., step=.05):
    """Rest, a straight rise to `peak`, a steady hold there, a straight descent, rest."""
    frames, t = [(0., start)], start
    for seconds, a, b in ((rise_sec, 0., peak), (hold_sec, peak, peak), (fall_sec, peak, 0.)):
        n = max(1, round(seconds / step))
        for i in range(1, n + 1):
            frames.append((a + (b - a) * i / n, t + seconds * i / n))
        t += seconds
    frames.append((0., t + .2))
    done = [machine.update(angle, ts) for angle, ts in frames]
    return [d for d in done if d]


def stiff_thresholds(progressive):
    # The web studio adapts rest / rise to the patient (rise = rest + 5) but keeps the physio's target.
    return RepetitionStateMachine(rest_threshold_deg=15., rising_start_deg=20., target_min_deg=80.,
                                  target_max_deg=100., min_hold_time_sec=.5, progressive_rom=progressive)


def test_progressive_mode_counts_a_stiff_patients_honest_attempt_the_normal_filter_would_drop():
    normal, progressive = stiff_thresholds(False), stiff_thresholds(True)
    assert normal.min_attempt_peak_deg == pytest.approx(44.)   # 20 + .4 * (80 - 20)
    assert progressive.min_attempt_peak_deg == pytest.approx(25.)  # the rise threshold + 5
    assert gesture(normal, 30., 3.) == [] and normal.ignored_gestures == 1
    reps = gesture(progressive, 30., 3.)
    assert len(reps) == 1 and progressive.ignored_gestures == 0 and reps[0].peak_abduction_deg == pytest.approx(30.)
    # With a steady hold at the patient's own peak, the attempt is counted and reaches its target.
    reps = held_gesture(progressive, 32., 1.5, 1.5, 1.5, start=10.)
    assert len(reps) == 1 and reps[0].target_reached and reps[0].hold_duration_sec >= .5


def test_progressive_mode_still_ignores_waves_and_flicks():
    machine = stiff_thresholds(True)
    assert gesture(machine, 23., 3.) == []  # barely over the rising threshold: a wave, not an attempt
    assert gesture(machine, 60., .6, start=10.) == []  # a flick
    # A scratch that pauses at its top: 0.8 s of real movement. The steady top earns the 0.5 s hold
    # credit, which would make it "last" 1.3 s: the filter must judge the real time.
    for ts in [20.05 + .05 * k for k in range(16)]:
        machine.update(40., ts)
    assert machine.current_phase == ExercisePhase.HOLD and sum(machine._durations.values()) >= 1.
    assert machine.update(0., 20.85) is None
    assert machine.rep_count == 0 and machine.ignored_gestures == 3
    assert len(held_gesture(machine, 40., 1., 1., 1., start=30.)) == 1
