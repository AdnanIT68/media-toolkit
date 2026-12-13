"""Small helpers for finding and running ffmpeg / ffprobe."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path


class FFmpegError(RuntimeError):
    """Raised when ffmpeg or ffprobe exits with a non-zero status."""


def _find(name: str) -> str:
    env = os.environ.get(f"MEDIAKIT_{name.upper()}")
    if env:
        return env
    found = shutil.which(name)
    if found:
        return found
    # winget installs ffmpeg outside PATH for shells opened before the install.
    winget = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    if winget.is_dir():
        for exe in sorted(winget.glob(f"*FFmpeg*/*/bin/{name}.exe"), reverse=True):
            return str(exe)
    raise FileNotFoundError(
        f"{name} not found. Install ffmpeg or set MEDIAKIT_{name.upper()} to its path."
    )


def ffmpeg_path() -> str:
    return _find("ffmpeg")


def ffprobe_path() -> str:
    return _find("ffprobe")


def run(args: list[str]) -> subprocess.CompletedProcess:
    """Run ffmpeg with the given arguments and return the completed process.

    stderr is captured because several filters (silencedetect, for one) report
    their results there.
    """
    cmd = [ffmpeg_path(), "-hide_banner", "-nostdin", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-15:])
        raise FFmpegError(f"ffmpeg failed ({proc.returncode}):\n{tail}")
    return proc


def probe(path: str | Path) -> dict:
    """Return ffprobe's JSON description (format + streams) of a media file."""
    cmd = [
        ffprobe_path(), "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise FFmpegError(f"ffprobe failed for {path}: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def duration(path: str | Path) -> float:
    return float(probe(path)["format"]["duration"])


def has_stream(path: str | Path, kind: str) -> bool:
    return any(s.get("codec_type") == kind for s in probe(path)["streams"])
