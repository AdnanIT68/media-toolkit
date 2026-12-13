"""Bold text-on-image thumbnails (YouTube 1280x720 by default)."""
from __future__ import annotations

from pathlib import Path
import os

from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\seguibl.ttf",   # Segoe UI Black
    r"C:\Windows\Fonts\arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
]


def find_font(explicit: str | None = None) -> str:
    for path in [explicit, os.environ.get("MEDIAKIT_FONT"), *FONT_CANDIDATES]:
        if path and Path(path).is_file():
            return path
    raise FileNotFoundError("no bold font found; pass --font or set MEDIAKIT_FONT")


def fit_font(font_path: str, text: str, max_width: int, max_height: int) -> ImageFont.FreeTypeFont:
    """Largest font size at which `text` fits in max_width x max_height."""
    lo, hi = 8, 400
    while lo < hi:
        mid = (lo + hi + 1) // 2
        font = ImageFont.truetype(font_path, mid)
        x0, y0, x1, y1 = font.getbbox(text)
        if x1 - x0 <= max_width and y1 - y0 <= max_height:
            lo = mid
        else:
            hi = mid - 1
    return ImageFont.truetype(font_path, lo)


def _hex(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _gradient(size: tuple[int, int], top: str, bottom: str) -> Image.Image:
    w, h = size
    a, b = _hex(top), _hex(bottom)
    column = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        column.putpixel((0, y), tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    return column.resize((w, h))


def make(lines: list[str], out: str | Path, background: str | Path | None = None,
         size: tuple[int, int] = (1280, 720), colors: list[str] | None = None,
         tag: str | None = None, font: str | None = None) -> Path:
    """Draw up to three title lines (and an optional pill tag) on a background."""
    if not 1 <= len(lines) <= 3:
        raise ValueError("give between one and three title lines")
    font_path = find_font(font)
    w, h = size
    if background:
        img = Image.open(background).convert("RGB")
        # Cover-crop the background to the target size.
        scale = max(w / img.width, h / img.height)
        img = img.resize((round(img.width * scale), round(img.height * scale)))
        left, top = (img.width - w) // 2, (img.height - h) // 2
        img = img.crop((left, top, left + w, top + h))
    else:
        img = _gradient(size, "#1b2a6b", "#06091c")

    colors = colors or ["#ffffff", "#ffcc00", "#ffffff"]
    margin = int(w * 0.05)
    line_h = int(h * 0.2)
    block_top = int(h * 0.18)
    shadow = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    stroke = max(2, h // 120)

    for i, text in enumerate(lines):
        text = text.upper()
        f = fit_font(font_path, text, int(w * 0.62), int(line_h * 0.8))
        y = block_top + i * line_h
        x0, y0 = f.getbbox(text)[:2]
        pos = (margin - x0, y - y0)
        sdraw.text((pos[0] + stroke * 2, pos[1] + stroke * 2), text, font=f, fill=(0, 0, 0, 200),
                   stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
        draw.text(pos, text, font=f, fill=colors[i % len(colors)], stroke_width=stroke, stroke_fill="#000000")

    if tag:
        f = fit_font(font_path, tag.upper(), int(w * 0.4), int(h * 0.055))
        tw = f.getbbox(tag.upper())[2] - f.getbbox(tag.upper())[0]
        top = block_top + len(lines) * line_h + int(h * 0.02)
        box = (margin, top, margin + tw + int(h * 0.1), top + int(h * 0.085))
        draw.rounded_rectangle(box, radius=(box[3] - box[1]) // 2, fill="#ffffff")
        draw.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), tag.upper(), font=f,
                  fill="#081230", anchor="mm")

    img = img.convert("RGBA")
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(stroke)))
    img.alpha_composite(layer)
    out = Path(out)
    img.convert("RGB").save(out, quality=92)
    return out
