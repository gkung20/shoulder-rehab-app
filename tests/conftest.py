"""Shared test helpers.

Tests that need a downloaded MediaPipe model use `requires_pose_model`: they run when the
model is installed (as in CI and on Marwane's PC) and skip with a clear reason otherwise.
"""
from pathlib import Path

import pytest

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
POSE_MODEL = MODELS_DIR / "pose_landmarker_full.task"

requires_pose_model = pytest.mark.skipif(
    not POSE_MODEL.exists(),
    reason="MediaPipe pose model missing: run 'python models/download_models.py pose_landmarker_full.task'",
)


@pytest.fixture(autouse=True)
def fresh_screen_cache():
    """Each test draws the exercise screen's static layer itself (it is cached between frames)."""
    from src.dashboard import _chrome
    _chrome.cache_clear()
    yield


@pytest.fixture(autouse=True)
def one_arm_wording():
    """Willy's shared script speaks of one arm sideways unless a test chose another exercise's wording
    (both arms, or the arm forward: Phase 10.1)."""
    from src.willy_lines import shared_script
    shared_script().variant = None
    yield
    shared_script().variant = None


@pytest.fixture(autouse=True)
def default_accessibility():
    """Normal text and colours unless a test turns the accessibility settings on (Phase 10.2)."""
    from src import accessibility
    accessibility.set_current(accessibility.Accessibility())
    yield
    accessibility.set_current(accessibility.Accessibility())


@pytest.fixture(autouse=True)
def default_silhouette_body():
    """The default guide body unless a test picks another: the tour's sex step and the web flow
    switch it for the whole process (merge: the side-on drawing tests ran after the tour's)."""
    from src import silhouette
    silhouette.use_body(silhouette.DEFAULT_BODY)
    yield
    silhouette.use_body(silhouette.DEFAULT_BODY)
