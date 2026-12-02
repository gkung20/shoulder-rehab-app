"""Phase 10.1: the third exercise, one arm raised forward (shoulder flexion), the camera beside the patient."""
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from src.config import ExerciseConfig
from src.cues import Cue, LINES, SETUP, text as cue_text
from src.exercises import get_exercise, load_exercises
from src.geometry import PoseLandmarkIndex as I
from src.session_processor import SessionProcessor, repetition_log, side_placement
from src.synthetic_pose import Point2D, body, rep_angles, side_body
from src.user_profile import Plan
from src.willy import ANCHORS, SIDE_ANCHORS, WillyGuide
from src.willy_lines import WillyScript

WIDTH, HEIGHT = 640, 480
REST = [0.] * 40  # calibration (0.6 s here) and the rest before the first movement


def config():
    c = ExerciseConfig.from_yaml()
    return replace(c, calibration=replace(c.calibration, duration_sec=.6), filtering=replace(c.filtering, ema_alpha=1))


def flexion_processor(arm="right", **plan):
    return SessionProcessor(config(), arm, exercise=get_exercise("flexion"),
                            plan=Plan(exercise="flexion", **plan) if plan else None)


def feed(processor, poses, start=0.):
    frames, t = [], start
    for pts, world in poses:
        frames.append(processor.process(pts, world, WIDTH, HEIGHT, t))
        t += 1 / 30
    return frames


def run(processor, angles, start=0., **pose):
    """Side-on frames at these arm angles; returns (frames, evaluations)."""
    frames = feed(processor, [side_body(angle, **pose) for angle in angles], start)
    return frames, [f.new_evaluation for f in frames if f.new_evaluation]


def one_rep(peak=95.):
    return rep_angles(peak=peak, rise=90)  # a three-second rise, a one-second hold, two seconds down


def with_point(pose, index, dy=0., visibility=None):
    pts, world = pose
    p = pts[index]
    pts[index] = Point2D(p.x, p.y + dy, p.visibility if visibility is None else visibility)
    return pts, world


# ------------------------------------------------------------------ the exercise and its counting

def test_the_exercise_file_loads_side_on():
    exercises = load_exercises()
    assert list(exercises) == ["abduction", "both_arms", "flexion"]
    exercise = exercises["flexion"]
    assert exercise.side_view and not exercise.both_arms and exercise.camera_view == "side"
    assert exercise.variant == "forward" and exercise.willy_demo == "raise_forward"
    assert exercise.short_name("fr") == "Bras devant" and exercise.short_name("en") == "Arm forward"
    assert exercise.name("fr") == "Flexion de l'épaule" and exercise.name("en") == "Shoulder flexion"
    assert get_exercise("abduction").variant is None and get_exercise("both_arms").variant == "both"
    assert not get_exercise("abduction").side_view


@pytest.mark.parametrize("arm, facing", [("right", "right"), ("right", "left"), ("left", "left"), ("left", "right")])
def test_forward_raises_are_counted_side_on(arm, facing):
    processor = flexion_processor(arm)
    assert processor.side_view and processor.arm == arm
    frames, evaluations = run(processor, REST + one_rep() * 3, arm=arm, facing=facing)
    assert len(evaluations) == 3 and all(e.is_correct for e in evaluations)
    rep = evaluations[0].metrics
    assert rep.arm == arm and rep.peak_abduction_deg == pytest.approx(95, abs=.5)
    assert rep.angle_reference == "torso" and rep.missing_metrics == ()
    assert rep.max_drift_deg is None  # side-on, drift out of the plane is not seen: not "missing" either
    assert all(f.status == "SUIVI ACTIF" for f in frames[40:])
    log = repetition_log(evaluations[0])
    assert log["derive_max_deg"] is None and log["angle_max_deg"] == pytest.approx(95, abs=.5)
    assert log["inclinaison_max_deg"] == 0 and log["coude_min_deg"] == pytest.approx(180, abs=.5)


def test_a_short_raise_is_counted_but_misses_the_target():
    _, evaluations = run(flexion_processor(), REST + one_rep(peak=60.))
    assert len(evaluations) == 1 and not evaluations[0].metrics.target_reached
    assert evaluations[0].metrics.peak_abduction_deg == pytest.approx(60, abs=.5)


def test_an_arm_behind_the_body_is_not_a_flexion():
    processor = flexion_processor()
    run(processor, REST)
    frames, evaluations = run(processor, [-40.] * 30 + [0.] * 10 + [-60.] * 30, start=2.)
    assert all(f.metrics["abduction"] == 0. for f in frames) and not evaluations
    frames, _ = run(processor, [40.] * 5, start=5.)
    assert frames[-1].metrics["abduction"] == pytest.approx(40, abs=.5)


# ------------------------------------------------------------------ placement: side-on, the right side

def test_facing_the_camera_asks_to_turn_side_on():
    processor = flexion_processor()
    frames = feed(processor, [body(0, 0)] * 5)
    assert frames[-1].status == "CALIBRATION" and frames[-1].cue.code == Cue.SIDE_ON
    assert not processor.calibrator.calibrated_data.is_calibrated
    run(processor, REST, start=1.)
    assert processor.calibrator.calibrated_data.is_calibrated
    frames = feed(processor, [body(90, 0)] * 3, start=3.)  # turned back to the camera mid-session
    assert frames[-1].status == "POSITION A AJUSTER" and frames[-1].cue.code == Cue.SIDE_ON
    assert frames[-1].metrics["abduction"] is None


@pytest.mark.parametrize("far_visibility", [.5, 1.])
def test_the_other_arm_toward_the_camera_is_the_wrong_side(far_visibility):
    # The far side either hidden by the body, or seen as well: then its depth tells them apart.
    frames, _ = run(flexion_processor("right"), [0.] * 5, arm="left", far_visibility=far_visibility)
    assert frames[-1].cue.code == Cue.WRONG_SIDE
    frames, _ = run(flexion_processor("left"), [0.] * 5, arm="left", far_visibility=far_visibility)
    assert frames[-1].cue.code != Cue.WRONG_SIDE


def test_a_hidden_side_or_elbow_is_asked_for():
    frames, _ = run(flexion_processor(), [0.] * 5, visibility=.3, far_visibility=.3)
    assert frames[-1].status == "CALIBRATION" and frames[-1].cue.code == Cue.SHOW_SIDE
    processor = flexion_processor()
    run(processor, REST)
    frames = feed(processor, [with_point(side_body(0.), I.RIGHT_ELBOW, visibility=.1)] * 3, start=2.)
    assert frames[-1].status == "EPAULES PRETES" and frames[-1].cue.code == Cue.SHOULDERS_READY_SHOW_ELBOW
    frames = feed(processor, [side_body(0., shift_y=.4)] * 3, start=3.)  # the hip below the picture
    assert frames[-1].status == "POSITION A AJUSTER" and frames[-1].cue.code == Cue.SHOW_SIDE


def test_the_tours_placement_check_reads_the_side_seen():
    assert side_placement([], None, WIDTH, HEIGHT, "right") is None
    assert side_placement(*side_body(0.), WIDTH, HEIGHT, "right") == (True, "Bonne position")
    assert side_placement(*side_body(0., arm="left", facing="left"), WIDTH, HEIGHT, "left") == (True, "Bonne position")
    assert side_placement(*body(0, 0), WIDTH, HEIGHT, "right") == (False, cue_text(Cue.SIDE_ON))
    assert side_placement(*side_body(0., arm="left"), WIDTH, HEIGHT, "right") == (False, cue_text(Cue.WRONG_SIDE))
    no_elbow = with_point(side_body(0.), I.RIGHT_ELBOW, visibility=.1)
    assert side_placement(*no_elbow, WIDTH, HEIGHT, "right") == (False, cue_text(Cue.SHOW_SIDE))


def test_the_side_on_cues_are_setup_cues_with_their_own_lines():
    script = WillyScript()
    for code, line_id in ((Cue.SIDE_ON, "E3.11"), (Cue.WRONG_SIDE, "E3.12"), (Cue.SHOW_SIDE, "E3.13"),
                          (Cue.CAL_SHOW_SIDE_REST, "E3.14")):
        assert code in SETUP and LINES[code] == line_id
        assert script.text(line_id, "fr") and script.text(line_id, "en")
    assert script.text("E3.11", "en") == "Turn sideways: the camera should see you side-on."


# ------------------------------------------------------------------ calibration and compensations

def test_side_calibration_learns_the_side_seen():
    processor = flexion_processor()
    feed(processor, [side_body(0.)])
    assert processor.calibrator.status_code == Cue.CAL_SHOW_SIDE_REST or processor.calibrator.is_calibrating
    run(processor, REST, start=1 / 30)
    data = processor.calibrator.calibrated_data
    assert data.is_calibrated and processor.resting_angle == 0.
    # Side-on the shoulders overlap: the scale is three quarters of the trunk length seen.
    assert data.baseline_shoulder_width == pytest.approx(.45 * .75, abs=.005)
    assert data.baseline_ear_shoulder_dist == pytest.approx(.15, abs=.005)
    assert data.baseline_trunk_lean_deg == pytest.approx(0, abs=.5)


def test_side_calibration_refuses_a_raised_arm_or_a_lean():
    processor = flexion_processor()
    frames, _ = run(processor, [75.] * 5)  # above the target minus the margin: not a rest
    assert frames[-1].cue.code == Cue.CAL_LOWER_ARM
    frames, _ = run(processor, [0.] * 5, start=1., lean=15.)
    assert frames[-1].cue.code == Cue.CAL_STRAIGHTEN
    assert not processor.calibrator.calibrated_data.is_calibrated


def test_leaning_back_is_flagged_live_and_after_the_movement():
    processor = flexion_processor()
    run(processor, REST)
    frames, evaluations = run(processor, one_rep(), start=2., lean=15.)
    assert any(f.cue.code == Cue.KEEP_TRUNK_STRAIGHT for f in frames)
    assert frames[60].metrics["lean"] == pytest.approx(15, abs=.5)
    # The angle is measured against the trunk: leaning back does not add to it.
    assert evaluations[0].metrics.peak_abduction_deg == pytest.approx(95, abs=.5)
    from src.rules_engine import ERR_TRUNK_LEAN
    assert ERR_TRUNK_LEAN in [error.category for error in evaluations[0].errors]


def test_a_shrug_is_measured_side_on():
    processor = flexion_processor()
    run(processor, REST)
    frames, _ = run(processor, [60.] * 5, start=2.)
    assert frames[-1].metrics["shrug"] == pytest.approx(0, abs=.01)
    frames = feed(processor, [with_point(side_body(60.), I.RIGHT_SHOULDER, dy=-.06)] * 5, start=2.2)
    assert frames[-1].metrics["shrug"] == pytest.approx(.06 / (.45 * .75), abs=.01)
    assert frames[-1].cue.code == Cue.KEEP_SHOULDER_LOW


# ------------------------------------------------------------------ Willy, the coach and the screens

def test_willy_turns_side_on_to_mirror_and_to_demonstrate():
    guide = WillyGuide()
    processor = flexion_processor()
    frames, _ = run(processor, REST + [i * 1.5 for i in range(60)])
    pose = None
    for step in range(30):
        pose = guide.update(frames[-1], "running", processor, mirror=True, now=step * .05)
    assert pose.side and pose.arm_r == pytest.approx(frames[-1].metrics["abduction"], abs=2) and pose.arm_l == 0
    assert guide._head_layer(pose).startswith("side_head_") and guide._arm_layer("L", pose) is None
    assert guide._arm_layer("R", pose) == f"side_armR_{int(round(pose.arm_r / 10) * 10):03d}"
    image = guide.compose()
    assert image.shape[2] == 4 and image[..., 3].max() > 0
    # The demo's circles land on the one shoulder and arm seen side-on.
    assert guide.anchor("shoulder_L", 560, 581) == guide.anchor("shoulder_R", 560, 581)
    assert SIDE_ANCHORS["arm_R"][0] < SIDE_ANCHORS["shoulder_R"][0] < ANCHORS["shoulder_R"][0]  # he faces left
    guide.demo_side, guide.demo_angle = "R", 90.
    guide.perform("demo", now=10.)
    for step in range(30):
        pose = guide.update(frames[-1], "ready", processor, now=10. + step * .05)
    assert pose.side and pose.arm_r == pytest.approx(90, abs=1)
    one_arm = SessionProcessor(config(), "right", exercise=get_exercise("abduction"))
    for step in range(30):
        pose = guide.update(frames[-1], "ready", one_arm, now=12. + step * .05)
    assert not pose.side  # the front view again for one arm sideways
    assert guide.anchor("shoulder_L", 560, 581) != guide.anchor("shoulder_R", 560, 581)


def test_willy_faces_the_patient_to_cheer():
    guide = WillyGuide()
    processor = flexion_processor()
    frames, _ = run(processor, REST)
    guide.perform("cheer", now=1.)
    pose = guide.update(frames[-1], "ready", processor, now=1.1)
    assert not pose.side


def test_the_coach_raises_the_arm_forward_and_the_figures_turn():
    from src.avatar_motion import AvatarMotion, arm_pose, demonstration, plane_angle
    from src.avatar_stage import AvatarStage
    from src.session_processor import FrameAnalysis
    from src.state_machine import ExercisePhase
    shoulder, elbow, wrist = arm_pose(90., "right", "sagittal")["right"]
    assert elbow - shoulder == pytest.approx([0, -.45, 0], abs=1e-9)  # in front of the figure (-Y)
    assert plane_angle((shoulder, elbow, wrist), "right", "sagittal") == pytest.approx(90)
    raised = demonstration(4.2, "right", 80, 1, "sagittal")["right"]
    assert plane_angle(raised, "right", "sagittal") == pytest.approx(80)
    motion = AvatarMotion()
    analysis = FrameAnalysis(0, metrics={"abduction": 60.}, status="SUIVI ACTIF")
    analysis.phase = ExercisePhase.HOLD
    for t in range(40):
        analysis.timestamp_sec = t / 30
        coach, user = motion.update(analysis, "running", 640, 480, "right", 80, 1, .6, plane="sagittal")
    assert plane_angle(coach["left"], "left", "sagittal") == pytest.approx(80, abs=1)  # mirrored: the left figure arm
    assert set(user) == {"left"} and plane_angle(user["left"], "left", "sagittal") == pytest.approx(60, abs=1)
    assert motion.resting_sides == {"right"}
    lost = FrameAnalysis(2., metrics={"abduction": None}, status="POSITION A AJUSTER")
    _, user = motion.update(lost, "running", 640, 480, "right", 80, 1, .6, plane="sagittal")
    assert user == {}
    # The stage turns both figures a quarter, the working arm toward the viewer, and back.
    stage = AvatarStage.__new__(AvatarStage)
    stage.characters = {"doctor": SimpleNamespace(root=Mock()), "male": SimpleNamespace(root=Mock())}
    stage.heading = 0.
    stage.turn(flexion_processor("right"))
    assert stage.heading == -90. and all(c.root.setH.call_args.args == (-90.,) for c in stage.characters.values())
    stage.turn(flexion_processor("left"))
    assert stage.heading == 90.
    stage.turn(SessionProcessor(config(), "right"))
    assert stage.heading == 0.


def test_lines_speak_of_the_arm_forward():
    script = WillyScript()
    script.variant = "forward"
    assert script.text("E4.01", "fr") == "Quand vous voulez, levez doucement le bras devant vous."
    assert script.text("E4.01", "en") == "Whenever you like, gently raise your arm in front of you."
    assert script.text("S6.01", "fr") == "Voici votre exercice : lever le bras devant vous."
    assert script.text("S6.05", "en") == "Keep your body straight, without leaning back."
    assert script.text("E4.05", "fr") == WillyScript().text("E4.05", "fr")  # lines without the arm's way don't change
    assert script.text("S4.12", "fr").startswith("Posez la caméra à côté de vous")


def test_the_guidance_speaks_of_the_arm_forward_and_of_turning():
    from src.dashboard import FORWARD_TEXT, patient_guidance
    from src.i18n import tr
    from src.rules_engine import cue_feedback
    from src.session_processor import FrameAnalysis
    processor = flexion_processor()
    assert patient_guidance(FrameAnalysis(0.), "ready", processor)[1].startswith("Mettez-vous de profil")
    for french in FORWARD_TEXT.values():
        assert tr(french, "en") != french, f"untranslated: {french}"
    facing = FrameAnalysis(0., status="POSITION A AJUSTER", cue=cue_feedback(Cue.SIDE_ON))
    assert patient_guidance(facing, "running", processor) == (
        "Tournez-vous de côté", "La caméra doit vous voir de profil.", "CADRAGE")
    wrong = FrameAnalysis(0., status="CALIBRATION", cue=cue_feedback(Cue.WRONG_SIDE))
    assert patient_guidance(wrong, "running", processor, lang="en")[:2] == (
        "Turn around", "Your working arm should be nearest the camera.")
    # One arm sideways keeps its own guidance for the same cue.
    one_arm = SessionProcessor(config(), "right")
    assert patient_guidance(facing, "running", one_arm)[0] == "Ajustez le cadrage"


@pytest.mark.parametrize("language, label, note", [
    ("fr", "De profil · angle mesuré", "De profil : l'autre bras n'est pas suivi"),
    ("en", "Side-on · measured angle", "Side-on: the other arm is not tracked")])
def test_the_3d_panel_says_the_figure_shows_the_measured_angle(monkeypatch, language, label, note):
    from src import dashboard
    from src.session_processor import FrameAnalysis
    drawn = []
    original = dashboard._Painter.put

    def put(self, point, text, font, color):
        drawn.append(text)
        return original(self, point, text, font, color)

    monkeypatch.setattr(dashboard._Painter, "put", put)
    stage = SimpleNamespace(resting_sides={"right"}, detailed_hands=0,
                            render=lambda analysis, processor, mode, source, output:
                            (np.full((output[1], output[0], 3), 240, np.uint8), True))
    camera = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
    dashboard.render_dashboard(camera, FrameAnalysis(1.), flexion_processor(), avatar_stage=stage, lang=language,
                               silhouette=None, cache=False)
    assert label in drawn and note in drawn
    drawn.clear()
    dashboard.render_dashboard(camera, FrameAnalysis(1.), SessionProcessor(config(), "right"), avatar_stage=stage,
                               lang=language, cache=False)
    assert label not in drawn and note not in drawn


def test_the_screen_has_no_silhouette_side_on():
    from src.patient_controls import patient_buttons
    assert "silhouette" not in [b.action for b in patient_buttons(avatars=False, silhouette=None)]
    assert "silhouette" in [b.action for b in patient_buttons(avatars=False, silhouette=True)]


# ------------------------------------------------------------------ the physio's choice, results, history

def test_the_physio_can_pick_the_arm_forward():
    from src.physio_settings import SettingsForm
    config_ = ExerciseConfig.from_yaml()
    exercises = load_exercises()
    plans = {key: Plan.from_config(exercise.apply(config_), key) for key, exercise in exercises.items()}
    names = {key: {lang: exercise.short_name(lang) for lang in ("fr", "en")} for key, exercise in exercises.items()}
    form = SettingsForm(plans["abduction"], plans=plans, both=("both_arms",), names=names)
    form.step("exercise", 1)
    form.step("exercise", 1)
    assert form.plan.exercise == "flexion" and form.value_text("exercise", "", "fr") == "Bras devant"
    form.step("arm", 1)  # the arm nearest the camera is chosen like one arm sideways
    assert form.plan.arm == "right" and form.value_text("arm", "", "fr") == "Droit"
    form.step("exercise", 1)
    assert form.plan.exercise == "abduction"  # round the three exercises
    assert form.all_plans()["flexion"].arm == "right"


def test_flexion_sessions_are_saved_without_a_drift_value(tmp_path, monkeypatch):
    from src import session_store
    monkeypatch.setenv("MOUVEMENT_DATA_DIR", str(tmp_path))
    _, evaluations = run(flexion_processor(), REST + one_rep() + one_rep(peak=85.))
    log = session_store.SessionLog.start("flexion", "right", Plan(exercise="flexion"))
    for i, evaluation in enumerate(evaluations):
        log.add_rep(evaluation, i * 6.)
    record = log.record()
    assert record["exercise"] == "flexion" and record["arm"] == "right"
    assert [rep["peak_deg"] for rep in record["reps"]] == [pytest.approx(95, abs=.5), pytest.approx(85, abs=.5)]
    assert np.isfinite(record["totals"]["best_peak_deg"])


def test_the_app_runs_a_flexion_session_from_the_physios_choice(monkeypatch, tmp_path):
    from dataclasses import asdict
    from src.willy_lines import shared_script
    from tests import app_fakes
    from tests.app_fakes import ScriptedWindow, make_app
    from tests.test_sets import patient

    def detect(self, frame, timestamp_ms):
        angle = 0. if self.calls < self.rest else self.cycle[(self.calls - self.rest) % len(self.cycle)]
        self.calls += 1
        landmarks, self.last_world_landmarks = side_body(angle)  # side-on, right arm nearest the camera
        return landmarks

    monkeypatch.setattr(app_fakes.FakeDetector, "detect", detect)
    plan = asdict(Plan(exercise="flexion", arm="right", reps_per_set=2, sets=1))
    window = ScriptedWindow(patient)
    app = make_app(monkeypatch, tmp_path, window, language="en", tour_done=True, plan=plan, exercise="flexion")
    assert app.exercise.id == "flexion" and app.processor.side_view and shared_script().variant == "forward"
    assert app.silhouette_state() is None
    assert app.run() == 0
    assert app.processor.rules_engine.session.total_repetitions == 2
    assert [r["exercise"] for r in app.exercise_sessions()] == ["flexion"]
    # The physio goes back to one arm sideways: its own history, Willy's own wording.
    app.set_exercise("abduction")
    assert not app.processor.side_view and shared_script().variant is None
    assert app.exercise_sessions() == [] and app.silhouette_state() is not None


def test_the_tour_sets_the_camera_up_beside_the_patient(tmp_path):
    from src.willy_lines import shared_script
    from tests.test_willy_tour import Harness
    shared_script().variant = "forward"
    h = Harness(tmp_path, language="fr")
    h.processor.side_view = True
    d = h.director
    h.frame()  # the director knows the session (and its side view) from the frames
    d._start(d._camera_setup())
    h.frame()
    assert h.line == "S4.01" and d.want_silhouette is False and d.allowed == ()
    h.until("S4.02")
    assert h.text == "Placez-vous de profil, à 2 mètres environ, le bras et la hanche bien visibles."
    h.until("S4.12")
    assert d.wants_tracking
    h.alignment = side_placement(*body(0, 0), WIDTH, HEIGHT, "right")
    h.until("E3.11", seconds=8)
    assert h.text == "Tournez-vous de côté : la caméra doit vous voir de profil."
    h.alignment = side_placement(*side_body(0., arm="left"), WIDTH, HEIGHT, "right")
    h.until("E3.12", seconds=8)
    h.alignment = side_placement(*side_body(0.), WIDTH, HEIGHT, "right")
    h.until("S4.09", seconds=8)
    h.run(4)
    assert not d.wants_tracking and h.line != "S4.10"  # no silhouette button to show side-on
