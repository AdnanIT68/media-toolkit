import os

import pytest
from PIL import Image

from mediakit import thumbnail
from mediakit.subtitles import Cue
from mediakit.transcribe import split_long, write


def test_split_long_shares_time_by_length():
    cue = Cue(0.0, 10.0, " ".join(["word"] * 40))  # 199 characters
    parts = split_long([cue], max_chars=84)
    assert len(parts) == 3
    assert parts[0].start == 0.0 and parts[-1].end == 10.0
    assert all(a.end == b.start for a, b in zip(parts, parts[1:]))
    assert all(len(p.text) <= 84 for p in parts)


def test_split_long_keeps_short_cues():
    cues = [Cue(0, 1, "short"), Cue(1, 2, "x" * 100)]  # a single long word cannot be split
    assert split_long(cues) == cues


def test_write_picks_format_from_suffix(tmp_path):
    cues = [Cue(0, 1, "hi")]
    assert write(cues, tmp_path / "a.vtt").read_text(encoding="utf-8").startswith("WEBVTT")
    assert write(cues, tmp_path / "a.srt").read_text(encoding="utf-8").startswith("1\n")


def test_load_audio_is_16k_mono(speech_like):
    from mediakit.transcribe import SAMPLE_RATE, load_audio
    samples = load_audio(speech_like)
    assert samples.dtype.name == "float32"
    assert abs(len(samples) / SAMPLE_RATE - 6.0) < 0.1
    assert samples.max() > 0.1  # the tone is there


@pytest.mark.skipif(not os.environ.get("MEDIAKIT_WHISPER_TEST"), reason="downloads/loads a Whisper model")
def test_transcribe_runs_on_tone(speech_like):
    from mediakit.transcribe import transcribe
    cues, lang = transcribe(speech_like, model="tiny", device="cpu")
    assert isinstance(cues, list) and isinstance(lang, str)


def test_thumbnail_size_and_text_drawn(tmp_path):
    out = thumbnail.make(["Episode 8", "Big derby"], tmp_path / "t.jpg", tag="Live")
    img = Image.open(out)
    assert img.size == (1280, 720)
    # White and yellow title pixels exist on the dark gradient.
    colors = img.convert("RGB").getcolors(maxcolors=1_000_000)
    assert any(r > 240 and g > 240 and b > 240 for _, (r, g, b) in colors)
    assert any(r > 230 and 180 < g < 225 and b < 60 for _, (r, g, b) in colors)


def test_thumbnail_cover_crops_background(tmp_path):
    bg = tmp_path / "bg.png"
    Image.new("RGB", (400, 400), "#336699").save(bg)
    out = thumbnail.make(["Hi"], tmp_path / "t.jpg", background=bg)
    assert Image.open(out).size == (1280, 720)


def test_thumbnail_rejects_too_many_lines(tmp_path):
    with pytest.raises(ValueError):
        thumbnail.make(["a", "b", "c", "d"], tmp_path / "t.jpg")
