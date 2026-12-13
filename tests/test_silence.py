from mediakit import ffmpeg, silence

LOG = """
[silencedetect @ 0000] silence_start: 1.0
[silencedetect @ 0000] silence_end: 3.0 | silence_duration: 2.0
[silencedetect @ 0000] silence_start: 4.0
"""


def test_parse_closes_trailing_silence_at_end():
    assert silence.parse_silencedetect(LOG, total=6.0) == [(1.0, 3.0), (4.0, 6.0)]


def test_parse_clamps_negative_start():
    log = "silence_start: -0.01\nsilence_end: 0.8 | silence_duration: 0.81"
    assert silence.parse_silencedetect(log, total=5) == [(0.0, 0.8)]


def test_keep_intervals_with_padding():
    keep = silence.keep_intervals([(1.0, 3.0), (4.0, 6.0)], total=6.0, padding=0.1)
    assert keep == [(0.0, 1.1), (2.9, 4.1)]


def test_keep_intervals_ignores_silence_shorter_than_padding():
    assert silence.keep_intervals([(1.0, 1.2)], total=3.0, padding=0.15) == [(0.0, 3.0)]


def test_keep_intervals_drops_tiny_fragments():
    keep = silence.keep_intervals([(0.0, 2.0), (2.1, 4.0)], total=5.0, padding=0.0, min_keep=0.2)
    assert keep == [(4.0, 5.0)]


def test_build_filter_audio_only():
    f = silence.build_filter([(0, 1), (2, 3)], video=False, audio=True)
    assert "[0:v]" not in f
    assert f.endswith("[a0][a1]concat=n=2:v=0:a=1[outa]")


def test_cut_removes_silence_end_to_end(speech_like, tmp_path):
    out = tmp_path / "cut.mp4"
    report = silence.cut(speech_like, out, min_silence=0.5, padding=0.1)
    assert report["input_seconds"] > 5.5
    # Two 1 s tones plus a little padding are left.
    assert 2.0 < report["output_seconds"] < 2.8
    assert len(report["kept"]) == 2
    assert ffmpeg.has_stream(out, "video") and ffmpeg.has_stream(out, "audio")
