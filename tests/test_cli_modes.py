"""Merge of marwanes-branch and zakaria-ver: which app the command line opens.

The OpenCV desktop app (Willy's home, the guided tour) stays the default; Zakaria's Rehab Studio is
opt-in with --web (--browser shows it in the browser). Progressive range of motion is always on in
the studio and opt-in (--progressive) in the desktop app. Nothing here opens a window or a camera.
"""
import pytest

import app_live_cv as cli
from src import app_log
from tests.app_fakes import ScriptedWindow, make_app


def test_the_desktop_app_is_the_default_and_the_studio_is_opt_in():
    _, args = cli.parse_args([])
    assert not args.web and not args.browser and not args.progressive
    assert cli.parse_args(["--web"])[1].web
    assert cli.parse_args(["--browser"])[1].web  # the browser shows the studio
    assert not cli.parse_args(["--legacy"])[1].web  # the old name of the desktop app still works
    _, args = cli.parse_args(["--web", "--exercise", "2", "--skip-home"])
    assert args.web and args.skip_home and cli.resolve_exercise_arg(args.exercise) == "flexion"


@pytest.mark.parametrize("argv", [["--web", "--legacy"], ["--legacy", "--browser"]])
def test_contradictory_ui_options_are_refused(argv, capsys):
    with pytest.raises(SystemExit):
        cli.parse_args(argv)
    assert "error" in capsys.readouterr().err


def test_main_opens_the_chosen_app(monkeypatch, tmp_path):
    monkeypatch.setenv("MOUVEMENT_DATA_DIR", str(tmp_path))
    opened = []

    class FakeApp:
        def __init__(self, args, config, profile):
            opened.append(("desktop", args.progressive, args.exercise))

        def run(self):
            return 0

    monkeypatch.setattr(cli, "App", FakeApp)
    monkeypatch.setattr(cli, "run_web_studio", lambda args, config: opened.append(("web", args.browser, args.exercise)) or 0)
    try:
        assert cli.main([]) == 0
        assert cli.main(["--progressive", "--exercise", "1"]) == 0
        assert cli.main(["--web"]) == 0
        assert cli.main(["--browser", "--exercise", "flexion"]) == 0
    finally:
        app_log.stop()
    assert opened == [("desktop", False, None), ("desktop", True, "abduction"),
                      ("web", False, None), ("web", True, "flexion")]


def test_the_desktop_app_counts_against_the_target_unless_progressive(monkeypatch, tmp_path):
    app = make_app(monkeypatch, tmp_path, ScriptedWindow(lambda window: None), tour_done=True)
    assert not app.progressive_rom and not app.processor.progressive_rom
    assert not app.processor.state_machine.progressive_rom and not app.processor.rules_engine.progressive_rom
    app = make_app(monkeypatch, tmp_path, ScriptedWindow(lambda window: None), args=("--progressive",), tour_done=True)
    assert app.progressive_rom and app.processor.progressive_rom and app.processor.state_machine.progressive_rom
