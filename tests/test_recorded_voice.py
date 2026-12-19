"""Recorded English lines: each clip says exactly its sentence; anything else uses the synthetic voice."""
import json
import threading
import wave

import numpy as np

from src import speech
from src.willy_lines import WillyScript

CLIPS = speech.recorded_clips("en")
# Every-visit lines (E) that no clip says, until they are recorded (MERGE_NOTES.md lists them):
# - no file was given for them on Marwane's branch;
# - Zakaria reworded them after the recording (the old clips stay in the folder, unused);
# - Zakaria added them (E3.15 seated side-on, E3.16, E6.16).
NOT_RECORDED_YET = (frozenset({"E6.07", "E6.14", "E6.15"})
                    | frozenset({"E3.01", "E3.13", "E3.14", "E4.02", "E4.03", "E4.04", "E4.05", "E4.06", "E6.04"})
                    | frozenset({"E3.15", "E3.16", "E6.16"}))


def _wav(path, seconds=.2, rate=22050, amplitude=8000):
    samples = (np.sin(np.linspace(0, 200, int(rate * seconds))) * amplitude).astype(np.int16)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(samples.tobytes())


class FakeSynthetic:
    label = "fake"

    def __init__(self):
        self.said, self.speeds = [], []

    def say(self, text, cancel, on_start=None):
        self.said.append(text)

    def set_speed(self, length_scale=None, speech_rate=130):
        self.speeds.append(length_scale)


def test_every_recorded_clip_exists_and_is_a_mono_wav():
    manifest = json.loads((speech.RECORDED_DIRECTORY / "en" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["test_only"] is True  # made on a free plan: regenerate before shipping
    assert len(manifest["clips"]) >= 130
    for clip_id in manifest["clips"]:
        path = speech.RECORDED_DIRECTORY / "en" / f"{clip_id}.wav"
        with wave.open(str(path), "rb") as wav:
            assert (wav.getnchannels(), wav.getsampwidth()) == (1, 2), clip_id
            assert wav.getnframes() > 4000, clip_id


def test_the_fixed_english_lines_of_sections_one_to_eight_are_recorded():
    script = WillyScript()
    fixed = [line_id for line_id in script.ids() if line_id[:2] in tuple(f"S{n}" for n in range(1, 9))
             and "{" not in script.entries[line_id]["en"] and not script.entries[line_id].get("one")]
    missing = [line_id for line_id in fixed if speech._clip_key(script.text(line_id, "en")) not in CLIPS]
    # The few that are not recorded are the exercise wordings, tested through their own sentences.
    assert len(missing) <= 5, missing


def test_the_fixed_english_lines_of_the_every_visit_sections_are_recorded():
    script = WillyScript()
    fixed = [line_id for line_id in script.ids("E") if "{" not in script.entries[line_id]["en"]
             and not script.entries[line_id].get("one")]
    missing = {line_id for line_id in fixed if speech._clip_key(script.text(line_id, "en")) not in CLIPS}
    # Changed in the merge (Zakaria first, MERGE_NOTES.md): Zakaria's wording of these lines wins,
    # so the clips recorded for the old wording no longer play; the list was {E6.07, E6.14, E6.15}.
    assert missing <= NOT_RECORDED_YET, sorted(missing)
    for line_id in ("E1.02", "E5.20", "E5.21", "E7.03", "E9.12"):
        assert speech._clip_key(script.text(line_id, "en")) in CLIPS, line_id


def test_a_recorded_sentence_plays_its_clip_and_others_use_the_synthetic_voice(tmp_path, monkeypatch):
    _wav(tmp_path / "A.wav")
    clips = {"Hi!": tmp_path / "A.wav"}
    synthetic, played, started = FakeSynthetic(), [], []
    monkeypatch.setattr(speech, "play_wav", lambda data, cancel: played.append(len(data)))
    voice = speech.RecordedSpeech(clips, synthetic)
    voice.say("Hi!", threading.Event(), on_start=started.append)
    voice.say("Something new", threading.Event())
    assert len(played) == 1 and len(started) == 1 and started[0].size
    assert synthetic.said == ["Something new"]


def test_slow_speech_skips_the_clips_because_a_recording_cannot_be_slowed(tmp_path, monkeypatch):
    _wav(tmp_path / "A.wav")
    synthetic, played = FakeSynthetic(), []
    monkeypatch.setattr(speech, "play_wav", lambda data, cancel: played.append(1))
    voice = speech.RecordedSpeech({"Hi!": tmp_path / "A.wav"}, synthetic, length_scale=1.3)
    voice.set_speed(1.3 * 1.2, 100)
    voice.say("Hi!", threading.Event())
    assert not played and synthetic.said == ["Hi!"]
    voice.set_speed(1.3, 130)
    voice.say("Hi!", threading.Event())
    assert played == [1]


def test_a_cancelled_line_is_not_played_and_a_missing_synthetic_voice_stays_silent(tmp_path, monkeypatch):
    _wav(tmp_path / "A.wav")
    played = []
    monkeypatch.setattr(speech, "play_wav", lambda data, cancel: played.append(1))
    voice = speech.RecordedSpeech({"Hi!": tmp_path / "A.wav"}, None)
    cancelled = threading.Event()
    cancelled.set()
    voice.say("Hi!", cancelled)
    voice.say("Not recorded", threading.Event())  # no synthetic voice: nothing happens, no error
    assert not played


def test_the_volume_scales_the_clip():
    path = speech.RECORDED_DIRECTORY / "en" / "S1.01.wav"
    full = np.frombuffer(wave.open(str(path)).readframes(100000), np.int16)
    half = _read(speech._scaled_wav(path.read_bytes(), .5))
    assert abs(int(np.abs(half).max()) - int(np.abs(full).max()) // 2) <= 2


def _read(data):
    import io
    with wave.open(io.BytesIO(data)) as wav:
        return np.frombuffer(wav.readframes(wav.getnframes()), np.int16)


def test_without_clips_for_a_language_the_synthetic_backend_is_used(monkeypatch):
    calls = []
    monkeypatch.setattr(speech, "_synthetic_backend", lambda *args: calls.append(args) or "synthetic")
    assert speech.create_speech_backend("auto", language="fr") == "synthetic"
    assert calls


# ------------------------------------------------------------ voice selection after the merge
# Zakaria's Edge neural voice is the default; the recorded clips are an opt-in (audio.recorded_voice)
# in front of whatever synthetic voice is configured, in English only.

def _fake_synthetic(monkeypatch, made=None):
    def make(*args):
        if made is not None:
            made.append(args)
        return FakeSynthetic()
    monkeypatch.setattr(speech, "_synthetic_backend", make)


def test_the_clips_are_off_by_default_and_the_configured_voice_speaks_alone(monkeypatch):
    from src.config import ExerciseConfig
    audio = ExerciseConfig.from_yaml().audio
    assert audio.backend == "edge" and audio.recorded_voice is False
    _fake_synthetic(monkeypatch)
    assert isinstance(speech.create_speech_backend("edge", language="en", edge_voice="en-US-AnaNeural"), FakeSynthetic)


def test_the_opt_in_puts_the_clips_in_front_of_the_synthetic_voice_in_english_only(monkeypatch):
    made = []
    _fake_synthetic(monkeypatch, made)
    english = speech.create_speech_backend("edge", language="en", edge_voice="en-US-AnaNeural", recorded=True)
    assert isinstance(english, speech.RecordedSpeech) and isinstance(english.synthetic, FakeSynthetic)
    assert english.label == "enregistrements + fake" and english.clips == CLIPS
    assert made[-1][0] == "edge" and made[-1][-1] == "en-US-AnaNeural"  # the Edge voice is the fallback
    french = speech.create_speech_backend("edge", language="fr", edge_voice="fr-FR-EloiseNeural", recorded=True)
    assert isinstance(french, FakeSynthetic)  # no French clips: never wrapped


def test_without_a_synthetic_voice_the_clips_still_speak(monkeypatch):
    def broken(*args):
        raise RuntimeError("no voice")
    monkeypatch.setattr(speech, "_synthetic_backend", broken)
    voice = speech.create_speech_backend("auto", language="en", recorded=True)
    assert isinstance(voice, speech.RecordedSpeech) and voice.synthetic is None and voice.label == "enregistrements"


def test_a_voice_made_while_slow_speech_is_on_skips_the_clips_until_the_normal_pace(tmp_path, monkeypatch):
    _fake_synthetic(monkeypatch)
    voice = speech.create_speech_backend("auto", language="en", length_scale=1.3 * 1.25, recorded=True,
                                         normal_length_scale=1.3)
    _wav(tmp_path / "A.wav")
    voice.clips = {"Hi!": tmp_path / "A.wav"}
    played = []
    monkeypatch.setattr(speech, "play_wav", lambda data, cancel: played.append(1))
    voice.say("Hi!", threading.Event())
    assert not played and voice.synthetic.said == ["Hi!"]
    voice.set_speed(1.3, 130)
    voice.say("Hi!", threading.Event())
    assert played == [1]


def test_only_the_lines_without_a_clip_are_prefetched_by_the_synthetic_voice():
    class Prefetching(FakeSynthetic):
        def __init__(self):
            super().__init__()
            self.prefetched = []

        def prefetch(self, texts, busy_check=None):
            self.prefetched.append((list(texts), busy_check))

    synthetic = Prefetching()
    voice = speech.RecordedSpeech({"Hi!": "A.wav"}, synthetic)
    busy = object()
    voice.prefetch(["Hi!", "Something new"], busy_check=busy)
    voice.prefetch(["Hi!"])  # everything recorded: nothing to warm
    assert synthetic.prefetched == [(["Something new"], busy)]
    speech.RecordedSpeech({"Hi!": "A.wav"}, FakeSynthetic()).prefetch(["x"])  # no prefetch: no error


def test_the_coach_asks_for_the_clips_only_when_the_setting_is_on(monkeypatch):
    from src import audio_feedback
    calls = []
    monkeypatch.setattr(audio_feedback, "create_speech_backend", lambda *args, **kwargs: calls.append(kwargs))
    default = audio_feedback.AudioCoach(enabled=False, backend="edge", length_scale=1.3)
    default._backend_for("en")
    assert "recorded" not in calls[-1] and calls[-1]["edge_voice"] == default.edge_voice_en
    opted = audio_feedback.AudioCoach(enabled=False, backend="edge", length_scale=1.3, recorded_voice=True)
    opted.length_scale = 1.3 * 1.25  # slow speech already on when the voice is made
    opted._backend_for("en")
    assert calls[-1]["recorded"] is True and calls[-1]["normal_length_scale"] == 1.3


def test_the_recorded_voice_setting_must_be_true_or_false():
    import pytest
    from src.config import AudioConfig, ExerciseConfig
    config = ExerciseConfig.from_yaml()
    assert AudioConfig(recorded_voice=True).recorded_voice is True
    config.audio = AudioConfig(recorded_voice="yes")
    with pytest.raises(ValueError):
        config.__post_init__()
