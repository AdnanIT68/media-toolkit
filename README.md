# mediakit

Small, scriptable building blocks for everyday video work: transcription, jump cuts, burned-in captions, HTML-to-video rendering and thumbnails. Python glue around **ffmpeg**, **faster-whisper**, **Playwright** and **Pillow**, with a test suite that builds its own test media.

I built it for my own YouTube and app-promo videos, where I script the edit end to end instead of using a timeline editor.

| Burned-in Whisper captions | Thumbnail generator | HTML animation rendered to MP4 |
|---|---|---|
| ![captions](docs/burned-subtitles.jpg) | ![thumbnail](docs/thumbnail.jpg) | ![render](docs/render-html.png) |

## What it does

| Command | What happens |
|---|---|
| `transcribe` | Speech to `.srt` / `.vtt` with faster-whisper (VAD on). Audio is decoded by ffmpeg to 16 kHz mono, so any container works, and long cues are split by length with time shared in proportion. |
| `cut-silence` | Runs ffmpeg `silencedetect`, turns its log into keep-intervals (with padding so words are not clipped) and builds one `trim`/`concat` filter graph, so the cut is a single encode. |
| `burn-subs` | Burns an SRT into the picture with the `subtitles` filter. Handles the Windows path escaping (`C\:/...`) that filter needs. |
| `render` | Renders a web page that defines `render(t)` frame by frame through a headless browser and pipes PNG frames into ffmpeg. Deterministic: no dropped frames, whatever the machine. |
| `thumbnail` | 1280x720 thumbnails: up to three auto-fitted title lines with outline and soft shadow, an optional pill tag, cover-cropped background or gradient. |

## Quick start

Needs Python 3.10+ and ffmpeg on PATH (or `MEDIAKIT_FFMPEG` / `MEDIAKIT_FFPROBE` pointing at the binaries).

```bash
pip install -r requirements.txt
python -m playwright install chromium     # or pass --browser msedge to use the system Edge

# A typical talking-head pipeline
python -m mediakit cut-silence raw.mp4 cut.mp4
python -m mediakit transcribe cut.mp4 --language en       # -> cut.srt
python -m mediakit burn-subs cut.mp4 cut.srt final.mp4

# Graphics
python -m mediakit thumbnail thumb.jpg "Media toolkit" "Cut. Caption. Ship." --tag "Python + ffmpeg"
python -m mediakit render examples/countdown.html countdown.mp4 --duration 4 --size 1080x1920
```

`cut-silence` prints what it kept:

```json
{
  "input_seconds": 14.73,
  "output_seconds": 9.13,
  "kept": [[0.0, 2.387], [4.971, 7.445], [10.01, 12.156], [12.603, 14.733]]
}
```

## Tests

```bash
pip install pytest
python -m pytest -q
```

Tests generate their own media with ffmpeg's `lavfi` sources (test pattern plus sine tones separated by silence), then check durations, streams, frame counts, sizes and pixel colours of the outputs. The pure parts (timestamp formatting, SRT round trip, silencedetect parsing, interval maths, filter graph building) are tested without ffmpeg.

| Variable | Effect |
|---|---|
| `MEDIAKIT_BROWSER=msedge` | Use an installed browser channel for the render tests. |
| `MEDIAKIT_SKIP_BROWSER=1` | Skip tests that need a browser. |
| `MEDIAKIT_WHISPER_TEST=1` | Also run a real Whisper transcription (downloads the `tiny` model). |

## Layout

```
mediakit/
  ffmpeg.py        locate and run ffmpeg/ffprobe, probe duration and streams
  transcribe.py    faster-whisper -> cues, ffmpeg audio decoding, cue splitting
  subtitles.py     SRT/VTT writing and parsing, burning captions
  silence.py       silencedetect parsing, keep-intervals, trim/concat graph
  render_html.py   Playwright frame-by-frame renderer piped into ffmpeg
  thumbnail.py     Pillow thumbnail layout
  __main__.py      command line
examples/countdown.html   minimal render(t) scene
tests/                    pytest suite
```

## License

MIT
