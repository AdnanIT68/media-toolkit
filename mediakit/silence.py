"""Find silent stretches with ffmpeg's silencedetect and cut them out (jump cuts)."""
from __future__ import annotations

from pathlib import Path
import re

from . import ffmpeg

_START = re.compile(r"silence_start:\s*(-?[\d.]+)")
_END = re.compile(r"silence_end:\s*(-?[\d.]+)")


def parse_silencedetect(stderr: str, total: float) -> list[tuple[float, float]]:
    """Turn silencedetect log lines into (start, end) silence intervals.

    A silence that runs to the end of the file has a start but no end line;
    it is closed at `total`.
    """
    intervals: list[tuple[float, float]] = []
    start: float | None = None
    for line in stderr.splitlines():
        if (m := _START.search(line)):
            start = max(0.0, float(m.group(1)))
        elif (m := _END.search(line)) and start is not None:
            intervals.append((start, min(total, float(m.group(1)))))
            start = None
    if start is not None:
        intervals.append((start, total))
    return intervals


def keep_intervals(silences: list[tuple[float, float]], total: float,
                   padding: float = 0.15, min_keep: float = 0.2) -> list[tuple[float, float]]:
    """Return the parts to keep: everything outside the silences.

    `padding` seconds of each silence are kept next to speech so cuts do not
    clip words; kept pieces shorter than `min_keep` are dropped.
    """
    keep = []
    cursor = 0.0
    for s_start, s_end in sorted(silences):
        cut_from = s_start + padding
        cut_to = s_end - padding
        if cut_to <= cut_from:
            continue  # silence too short to be worth cutting
        if cut_from - cursor >= min_keep:
            keep.append((round(cursor, 3), round(cut_from, 3)))
        cursor = max(cursor, cut_to)
    if total - cursor >= min_keep:
        keep.append((round(cursor, 3), round(total, 3)))
    return keep


def detect(path: str | Path, noise_db: float = -35.0, min_silence: float = 0.6) -> list[tuple[float, float]]:
    proc = ffmpeg.run([
        "-i", str(path), "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
        "-f", "null", "-",
    ])
    return parse_silencedetect(proc.stderr, ffmpeg.duration(path))


def build_filter(keep: list[tuple[float, float]], video: bool, audio: bool) -> str:
    """Build a filter_complex that trims each kept piece and concatenates them."""
    parts, labels = [], []
    for i, (a, b) in enumerate(keep):
        if video:
            parts.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]")
            labels.append(f"[v{i}]")
        if audio:
            parts.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]")
            labels.append(f"[a{i}]")
    out = ("[outv]" if video else "") + ("[outa]" if audio else "")
    parts.append(f"{''.join(labels)}concat=n={len(keep)}:v={int(video)}:a={int(audio)}{out}")
    return ";".join(parts)


def cut(path: str | Path, out: str | Path, noise_db: float = -35.0,
        min_silence: float = 0.6, padding: float = 0.15) -> dict:
    """Remove silent stretches from a video or audio file.

    Returns a small report: original and new duration and the kept intervals.
    """
    total = ffmpeg.duration(path)
    keep = keep_intervals(detect(path, noise_db, min_silence), total, padding)
    if not keep:
        raise ValueError("the whole file is silent at this threshold; nothing to keep")
    video = ffmpeg.has_stream(path, "video")
    audio = ffmpeg.has_stream(path, "audio")
    args = ["-y", "-i", str(path), "-filter_complex", build_filter(keep, video, audio)]
    if video:
        args += ["-map", "[outv]", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p"]
    if audio:
        args += ["-map", "[outa]", "-c:a", "aac", "-b:a", "160k"]
    ffmpeg.run([*args, str(out)])
    return {"input_seconds": round(total, 2), "output_seconds": round(ffmpeg.duration(out), 2), "kept": keep}
