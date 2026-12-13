import pytest

from mediakit import ffmpeg
from mediakit.subtitles import Cue, burn, format_timestamp, parse_srt, to_srt, to_vtt, wrap


def test_format_timestamp():
    assert format_timestamp(0) == "00:00:00,000"
    assert format_timestamp(3661.5) == "01:01:01,500"
    assert format_timestamp(59.9996) == "00:01:00,000"  # rounds up across the second
    assert format_timestamp(1.25, ".") == "00:00:01.250"
    with pytest.raises(ValueError):
        format_timestamp(-1)


def test_wrap_keeps_short_text_and_splits_long():
    assert wrap("  hello   world ") == "hello world"
    wrapped = wrap("one two three four five six seven eight nine ten eleven twelve", width=30)
    assert all(len(line) <= 30 for line in wrapped.splitlines())
    assert len(wrapped.splitlines()) == 3


def test_srt_round_trip():
    cues = [Cue(0.0, 1.5, "Hello"), Cue(2.0, 4.25, "Dobar dan, kako ste?")]
    text = to_srt(cues)
    assert text.startswith("1\n00:00:00,000 --> 00:00:01,500\nHello\n")
    assert parse_srt(text) == cues


def test_vtt_header_and_dot_separator():
    text = to_vtt([Cue(1, 2, "x")])
    assert text.startswith("WEBVTT\n")
    assert "00:00:01.000 --> 00:00:02.000" in text


def test_burn_subtitles(silent_video, tmp_path):
    srt = tmp_path / "subs with space.srt"  # spaces and the drive colon must be escaped
    srt.write_text(to_srt([Cue(0.2, 1.8, "Test subtitle")]), encoding="utf-8")
    out = burn(silent_video, srt, tmp_path / "burned.mp4")
    assert out.exists()
    assert abs(ffmpeg.duration(out) - 2.0) < 0.2
    assert not ffmpeg.has_stream(out, "audio")
