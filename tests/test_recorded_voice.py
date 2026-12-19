"""Recorded English lines: each clip says exactly its sentence; anything else uses the synthetic voice."""
import json
import threading
import wave

import numpy as np

from src import speech
from src.willy_lines import WillyScript

CLIPS = speech.recorded_clips("en")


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
    # Not recorded yet: E6.07, E6.14 and E6.15 (no file was given for them). Merge: E3.13, E3.14
    # and E4.06 take Zakaria's wording (hip optional, seated or standing, lower all the way to rest)
    # and E3.15, E3.16 and E6.16 are his new lines: to record (MERGE_NOTES.md).
    assert missing <= {"E6.07", "E6.14", "E6.15", "E3.13", "E3.14", "E4.06", "E3.15", "E3.16", "E6.16"}, sorted(missing)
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
