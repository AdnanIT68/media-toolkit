import os
from pathlib import Path

import pytest

from mediakit import ffmpeg

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "countdown.html"


@pytest.mark.skipif(os.environ.get("MEDIAKIT_SKIP_BROWSER") == "1", reason="needs a browser for Playwright")
def test_render_countdown(tmp_path):
    pytest.importorskip("playwright")
    from mediakit.render_html import render
    out = render(EXAMPLE, tmp_path / "c.mp4", duration=1, fps=10, width=320, height=240,
                 browser_channel=os.environ.get("MEDIAKIT_BROWSER"), progress=None)
    info = ffmpeg.probe(out)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"]) == (320, 240)
    assert int(video["nb_frames"]) == 10


def test_render_requires_render_function(tmp_path):
    pytest.importorskip("playwright")
    if os.environ.get("MEDIAKIT_SKIP_BROWSER") == "1":
        pytest.skip("needs a browser")
    from mediakit.render_html import render
    page = tmp_path / "empty.html"
    page.write_text("<html><body></body></html>", encoding="utf-8")
    with pytest.raises(ValueError, match="render"):
        render(page, tmp_path / "x.mp4", duration=0.2, fps=5, width=64, height=64,
               browser_channel=os.environ.get("MEDIAKIT_BROWSER"), progress=None)
