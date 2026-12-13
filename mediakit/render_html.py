"""Render an HTML/JS animation to MP4, frame by frame, deterministically.

The page must define a global `render(t)` function that draws the scene at
time `t` (seconds). Because each frame is requested explicitly instead of
recorded in real time, the output never drops frames, whatever the machine.
"""
from __future__ import annotations

from pathlib import Path
import subprocess

from . import ffmpeg


def render(html: str | Path, out: str | Path, duration: float, fps: int = 30,
           width: int = 1080, height: int = 1920, browser_channel: str | None = None,
           crf: int = 18, progress=print) -> Path:
    from playwright.sync_api import sync_playwright

    html, out = Path(html).resolve(), Path(out)
    frames = int(round(duration * fps))
    cmd = [
        ffmpeg.ffmpeg_path(), "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png", "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-frames:v", str(frames), "-movflags", "+faststart", "-an", str(out),
    ]
    encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        with sync_playwright() as p:
            # channel="msedge" uses the system Edge when Playwright's Chromium is not installed.
            browser = p.chromium.launch(channel=browser_channel) if browser_channel else p.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(html.as_uri())
            page.wait_for_load_state("load")
            if not page.evaluate("typeof render === 'function'"):
                raise ValueError(f"{html.name} must define a global render(t) function")
            for i in range(frames):
                page.evaluate("t => render(t)", i / fps)
                encoder.stdin.write(page.screenshot(type="png"))
                if progress and i % fps == 0:
                    progress(f"frame {i}/{frames}")
            browser.close()
    finally:
        encoder.stdin.close()
        code = encoder.wait()
    if code != 0:
        raise ffmpeg.FFmpegError(f"encoder exited with {code}")
    return out
