"""Subtitle formats (SRT / WebVTT) and burning subtitles into video."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import textwrap

from . import ffmpeg


@dataclass(frozen=True)
class Cue:
    start: float  # seconds
    end: float
    text: str


def format_timestamp(seconds: float, sep: str = ",") -> str:
    """Format seconds as HH:MM:SS,mmm (SRT) or HH:MM:SS.mmm (VTT)."""
    if seconds < 0:
        raise ValueError("timestamp cannot be negative")
    total_ms = int(round(seconds * 1000))
    hours, rest = divmod(total_ms, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    secs, ms = divmod(rest, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{sep}{ms:03d}"


def wrap(text: str, width: int = 42) -> str:
    """Wrap a cue to at most two balanced-ish lines of `width` characters."""
    text = " ".join(text.split())
    if len(text) <= width:
        return text
    return "\n".join(textwrap.wrap(text, width=width))


def to_srt(cues: list[Cue], width: int = 42) -> str:
    blocks = []
    for i, cue in enumerate(cues, 1):
        blocks.append(
            f"{i}\n{format_timestamp(cue.start)} --> {format_timestamp(cue.end)}\n{wrap(cue.text, width)}\n"
        )
    return "\n".join(blocks)


def to_vtt(cues: list[Cue], width: int = 42) -> str:
    blocks = ["WEBVTT\n"]
    for cue in cues:
        blocks.append(
            f"{format_timestamp(cue.start, '.')} --> {format_timestamp(cue.end, '.')}\n{wrap(cue.text, width)}\n"
        )
    return "\n".join(blocks)


_SRT_TIME = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{3})")


def _parse_time(value: str) -> float:
    m = _SRT_TIME.fullmatch(value.strip())
    if not m:
        raise ValueError(f"bad timestamp: {value!r}")
    h, mnt, s, ms = (int(g) for g in m.groups())
    return h * 3600 + mnt * 60 + s + ms / 1000


def parse_srt(text: str) -> list[Cue]:
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = block.splitlines()
        if len(lines) < 2:
            continue
        timing_idx = 1 if "-->" not in lines[0] else 0
        start, end = lines[timing_idx].split("-->")
        cues.append(Cue(_parse_time(start), _parse_time(end), "\n".join(lines[timing_idx + 1:])))
    return cues


def _filter_path(path: Path) -> str:
    """Escape a path for use inside an ffmpeg filter argument.

    The subtitles filter parses its argument twice, so on Windows the drive
    colon must be escaped (C\\:/...) and backslashes turned into slashes.
    """
    p = str(path.resolve()).replace("\\", "/")
    return p.replace(":", r"\:").replace("'", r"\'")


def burn(video: str | Path, srt: str | Path, out: str | Path,
         font_size: int = 22, crf: int = 20) -> Path:
    """Render the SRT subtitles permanently into the video picture."""
    out = Path(out)
    style = f"FontSize={font_size},Outline=2,Shadow=0,MarginV=40"
    vf = f"subtitles='{_filter_path(Path(srt))}':force_style='{style}'"
    args = ["-y", "-i", str(video), "-vf", vf, "-c:v", "libx264", "-crf", str(crf),
            "-preset", "medium", "-pix_fmt", "yuv420p"]
    args += ["-c:a", "copy"] if ffmpeg.has_stream(video, "audio") else ["-an"]
    ffmpeg.run([*args, str(out)])
    return out
