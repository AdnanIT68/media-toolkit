"""Speech-to-text with faster-whisper, written out as SRT or WebVTT."""
from __future__ import annotations

from pathlib import Path

from .subtitles import Cue, to_srt, to_vtt


def split_long(cues: list[Cue], max_chars: int = 84) -> list[Cue]:
    """Split cues that are too long to read into shorter ones.

    Time is shared out in proportion to the length of each piece, splitting on
    word boundaries.
    """
    result = []
    for cue in cues:
        words = cue.text.split()
        if len(cue.text) <= max_chars or len(words) < 2:
            result.append(cue)
            continue
        pieces, current = [], []
        for word in words:
            if current and len(" ".join([*current, word])) > max_chars:
                pieces.append(" ".join(current))
                current = []
            current.append(word)
        pieces.append(" ".join(current))
        total_chars = sum(len(p) for p in pieces)
        t = cue.start
        for i, piece in enumerate(pieces):
            end = cue.end if i == len(pieces) - 1 else t + (cue.end - cue.start) * len(piece) / total_chars
            result.append(Cue(round(t, 3), round(end, 3), piece))
            t = end
    return result


SAMPLE_RATE = 16_000


def load_audio(media: str | Path):
    """Decode any audio/video file to 16 kHz mono float32 with ffmpeg.

    Doing this with ffmpeg instead of faster-whisper's PyAV decoder avoids
    breakage when the installed PyAV and faster-whisper versions disagree.
    """
    import subprocess
    import numpy as np
    from . import ffmpeg

    cmd = [ffmpeg.ffmpeg_path(), "-nostdin", "-v", "error", "-i", str(media),
           "-f", "f32le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        raise ffmpeg.FFmpegError(proc.stderr.decode("utf-8", "replace").strip())
    return np.frombuffer(proc.stdout, dtype=np.float32)


def transcribe(media: str | Path, model: str = "large-v3-turbo", language: str | None = None,
               device: str = "auto", compute_type: str = "default") -> tuple[list[Cue], str]:
    """Transcribe audio/video and return (cues, detected_language)."""
    from faster_whisper import WhisperModel  # heavy import, only when needed

    whisper = WhisperModel(model, device=device, compute_type=compute_type)
    segments, info = whisper.transcribe(load_audio(media), language=language, vad_filter=True)
    cues = [Cue(s.start, s.end, s.text.strip()) for s in segments if s.text.strip()]
    return split_long(cues), info.language


def write(cues: list[Cue], out: str | Path) -> Path:
    out = Path(out)
    text = to_vtt(cues) if out.suffix.lower() == ".vtt" else to_srt(cues)
    out.write_text(text, encoding="utf-8")
    return out
