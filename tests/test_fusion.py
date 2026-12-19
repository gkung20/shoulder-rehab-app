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


# ------------------------------------------------------------------ trap 4 and 12: voices and shared settings


def test_the_shared_settings_keep_the_offline_voice_and_the_calm_desktop_pace():
    config = ExerciseConfig.from_yaml()
    audio = config.audio
    assert audio.backend == "auto" and audio.recorded_clips is True
    assert (audio.guidance_mode, audio.announce_every_reps, audio.min_interval_sec, audio.repeat_cooldown_sec,
            audio.warning_persistence_sec) == ("essential", 5, 8., 40., 1.5)
    assert config.filtering.min_landmark_visibility == pytest.approx(.60)


def test_the_web_visit_speaks_every_phase_with_one_voice(monkeypatch):
    from dataclasses import asdict, replace
    from src import audio_feedback
    from src.app_backend import FIXED_REPS, WEB_AUDIO
    asked = []
    monkeypatch.setattr(audio_feedback, "create_speech_backend", lambda *a, **kwargs: asked.append(kwargs))
    base = ExerciseConfig.from_yaml().audio
    web = audio_feedback.AudioCoach(enabled=False, **asdict(replace(base, **WEB_AUDIO)))
    desktop = audio_feedback.AudioCoach(enabled=False, **asdict(base))
    assert web.guidance_mode == "complete" and web.announce_every_reps <= FIXED_REPS
    web._backend_for("en")
    desktop._backend_for("en")
    assert [kwargs["recorded"] for kwargs in asked] == [False, True]  # the clips: desktop tour only


def test_the_order_of_voices(monkeypatch, tmp_path):
    from src import speech
    monkeypatch.setattr(speech, "recorded_clips", lambda language: {"Hi!": tmp_path / "A.wav"} if language == "en" else {})
    monkeypatch.setattr(speech, "_synthetic_backend", lambda backend, *a, **kwargs: f"synthetic {backend}")
    with_clips = speech.create_speech_backend("auto", language="en")
    assert isinstance(with_clips, speech.RecordedSpeech) and with_clips.synthetic == "synthetic auto"
    assert speech.create_speech_backend("auto", language="en", recorded=False) == "synthetic auto"
    assert speech.create_speech_backend("auto", language="fr") == "synthetic auto"  # no French clips
    assert speech.create_speech_backend("edge", language="en") == "synthetic edge"  # one voice, never mixed


def test_edges_local_fallback_never_plays_the_clips(monkeypatch, tmp_path):
    from src import speech
    asked = []
    engine = speech.EdgeNeuralSpeech(language="en", cache_dir=tmp_path)
    monkeypatch.setattr(speech, "create_speech_backend", lambda *a, **kwargs: asked.append(kwargs) or object())
    try:
        engine._get_fallback()
    finally:
        engine._fallback = None
        engine.close()
    assert asked[0]["recorded"] is False and asked[0]["language"] == "en"


def test_edge_uses_the_local_voice_at_once_after_a_network_failure(monkeypatch, tmp_path):
    import threading
    from src import speech
    fetched, said = [], []

    def offline(self, text, cancel=None):
        fetched.append(text)
        raise OSError("no network")

    class Local:
        def say(self, text, cancel, on_start=None):
            said.append(text)

    monkeypatch.setattr(speech.EdgeNeuralSpeech, "_fetch_mp3", offline)
    engine = speech.EdgeNeuralSpeech(language="en", cache_dir=tmp_path)
    monkeypatch.setattr(engine, "_get_fallback", lambda: Local())
    try:
        for text in ("Raise your arm.", "Hold it there.", "Now lower it."):
            engine.say(text, threading.Event())
        assert said == ["Raise your arm.", "Hold it there.", "Now lower it."]
        assert len(fetched) == 1  # one network try, not one per line (about 14 s each)
        engine._offline_until = 0.  # EDGE_RETRY_SEC later: the network is tried again
        engine.say("Well done.", threading.Event())
        assert len(fetched) == 2 and said[-1] == "Well done."
    finally:
        engine.close()


# ------------------------------------------------------------------ trap 10: the journal in the web flow


def test_the_web_visits_measurements_reach_the_journal(monkeypatch, tmp_path):
    """app_live_cv.main() starts the journal before choosing the UI; the web controller builds
    its processor like this (progressive range, seated plan), in the same process."""
    from src import app_log
    from src.exercises import get_exercise
    from src.session_processor import SessionProcessor
    from src.user_profile import Plan
    from tests.test_flexion import config
    monkeypatch.setenv("MOUVEMENT_DATA_DIR", str(tmp_path))
    journal = app_log.setup(console=False)
    try:
        processor = SessionProcessor(config(), "right", exercise=get_exercise("flexion"),
                                     plan=Plan(exercise="flexion", seated=True, reps_per_set=2, sets=1),
                                     progressive_rom=True)
        feed(processor, hip_hidden(REST + one_rep(peak=40.)))
        journal.handler.flush()
        text = journal.path.read_text(encoding="utf-8")
    finally:
        app_log.stop()
    assert "Repetition 1 comptee : pic 40 deg" in text and "reference vertical" in text
    assert "Vue de profil" in text and "assis: verticale utilisee" in text  # Marwane's side-on log


# ------------------------------------------------------------------ the default (web) UI: safety and offline


def test_the_web_check_in_states_the_safety_rules_and_never_waits_for_the_cdn():
    from pathlib import Path
    ui = Path(__file__).resolve().parents[1] / "src" / "ui"
    html, js = (ui / "index.html").read_text(encoding="utf-8"), (ui / "app.js").read_text(encoding="utf-8")
    assert 'data-i18n="safetyRules"' in html and js.count("safetyRules:") == 2  # English and French
    cdn = [line for line in html.splitlines() if "<script" in line and "cdn.jsdelivr.net" in line]
    assert len(cdn) == 2 and all(" async " in line for line in cdn)


def test_the_desktop_app_follows_the_physios_plan(monkeypatch, tmp_path):
    """The physio settings set targets and an upper limit; the desktop app keeps evaluating against
    them (Marwane), the web visit is the progressive protocol (Zakaria): both stay reachable."""
    from tests.app_fakes import ScriptedWindow, make_app
    app = make_app(monkeypatch, tmp_path, ScriptedWindow())
    assert app.progressive_rom is False and app.processor.progressive_rom is False
    assert app.processor.rules_engine.progressive_rom is False
