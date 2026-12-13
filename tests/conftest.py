"""Test fixtures build their media with ffmpeg's lavfi sources, so no sample files are needed."""
import pytest

from mediakit import ffmpeg


@pytest.fixture
def speech_like(tmp_path):
    """6 s clip: 1 s tone, 2 s silence, 1 s tone, 2 s silence, with a test picture."""
    out = tmp_path / "speech_like.mp4"
    tone = "sine=frequency=440:sample_rate=44100"
    ffmpeg.run([
        "-y",
        "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=6",
        "-f", "lavfi", "-i",
        f"{tone}:duration=1,apad=pad_dur=2[a1];{tone}:duration=1,apad=pad_dur=2[a2];[a1][a2]concat=n=2:v=0:a=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out),
    ])
    return out


@pytest.fixture
def silent_video(tmp_path):
    out = tmp_path / "video.mp4"
    ffmpeg.run([
        "-y", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out),
    ])
    return out
