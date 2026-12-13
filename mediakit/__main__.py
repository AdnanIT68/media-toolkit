"""Command line: python -m mediakit <command> ..."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _transcribe(a):
    from . import transcribe
    cues, lang = transcribe.transcribe(a.media, model=a.model, language=a.language, device=a.device)
    out = a.out or str(Path(a.media).with_suffix(".srt"))
    transcribe.write(cues, out)
    print(f"{len(cues)} cues, language={lang} -> {out}")


def _cut_silence(a):
    from . import silence
    report = silence.cut(a.media, a.out, noise_db=a.noise, min_silence=a.min_silence, padding=a.padding)
    print(json.dumps(report, indent=2))


def _burn(a):
    from . import subtitles
    print(subtitles.burn(a.video, a.srt, a.out, font_size=a.font_size))


def _render(a):
    from . import render_html
    w, h = (int(v) for v in a.size.lower().split("x"))
    print(render_html.render(a.html, a.out, a.duration, fps=a.fps, width=w, height=h,
                             browser_channel=a.browser))


def _thumbnail(a):
    from . import thumbnail
    print(thumbnail.make(a.lines, a.out, background=a.background, tag=a.tag, font=a.font))


def main(argv=None):
    p = argparse.ArgumentParser(prog="mediakit", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("transcribe", help="speech to SRT/VTT with faster-whisper")
    s.add_argument("media")
    s.add_argument("-o", "--out", help="output .srt or .vtt (default: next to the input)")
    s.add_argument("--model", default="large-v3-turbo")
    s.add_argument("--language", help="e.g. en, bs, hr; detected when omitted")
    s.add_argument("--device", default="auto", help="auto, cpu or cuda")
    s.set_defaults(func=_transcribe)

    s = sub.add_parser("cut-silence", help="remove silent stretches (jump cuts)")
    s.add_argument("media")
    s.add_argument("out")
    s.add_argument("--noise", type=float, default=-35.0, help="silence threshold in dB")
    s.add_argument("--min-silence", type=float, default=0.6, help="shortest silence to cut, seconds")
    s.add_argument("--padding", type=float, default=0.15, help="silence kept around speech, seconds")
    s.set_defaults(func=_cut_silence)

    s = sub.add_parser("burn-subs", help="burn an SRT file into the video picture")
    s.add_argument("video")
    s.add_argument("srt")
    s.add_argument("out")
    s.add_argument("--font-size", type=int, default=22)
    s.set_defaults(func=_burn)

    s = sub.add_parser("render", help="render an HTML animation with render(t) to MP4")
    s.add_argument("html")
    s.add_argument("out")
    s.add_argument("--duration", type=float, required=True)
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--size", default="1080x1920", help="WIDTHxHEIGHT")
    s.add_argument("--browser", help="Playwright channel, e.g. msedge or chrome")
    s.set_defaults(func=_render)

    s = sub.add_parser("thumbnail", help="bold text-on-image thumbnail")
    s.add_argument("out")
    s.add_argument("lines", nargs="+", help="one to three title lines")
    s.add_argument("--background")
    s.add_argument("--tag", help="small pill label under the title")
    s.add_argument("--font")
    s.set_defaults(func=_thumbnail)

    args = p.parse_args(argv)
    try:
        args.func(args)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
