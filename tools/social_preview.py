"""Build 1280x640 Direction 1 GitHub social preview cards for MedMLX repositories.

Direction 1 pairs a slim pure-black top bar (the crimson/white MedMLX wordmark on
the left and a clean model display title on the right) with full-width model
visuals underneath.

    python tools/social_preview.py "TotalSegmentator" torso.webp axial.webp -o out.png
    python tools/social_preview.py "SegResNet" venous.png mask.png view3d.png --zero-bg 12 -o out.png
    python tools/social_preview.py "MLX-Generate-CTMR" a.png b.png c.png d.png e.png f.png --rows 2 --trim -o out.png
"""

from __future__ import annotations

import argparse
import io
import math
import os
import sys
import tempfile
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path

import cairosvg
from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).parent))
import make_brand
from textpath import cap_height, text_path

WIDTH = 1280
HEIGHT = 640
MARGIN = 52
TOP_BAR_HEIGHT = 104
BOTTOM_PAD = 36
MAX_BYTES = 1_000_000
TITLE_SIZE = 28.0
WORDMARK_CAP = 35.0
WORDMARK_TOP = 34.0


class Arguments(argparse.Namespace):
    title: str
    panels: list[Path]
    output: Path
    gap: int
    rows: int
    row_gap: int
    trim: bool
    zero_bg: int


def zero_background(image: Image.Image, floor: int) -> Image.Image:
    """Clamp a uniform dark backdrop floor cleanly to pure black (#000000)."""
    rgb = image.convert("RGB")
    if floor <= 0:
        return rgb
    if floor >= 255:
        raise ValueError("zero_bg floor must be between 0 and 254")
    scale = 255.0 / (255.0 - floor)
    channel = [0 if value <= floor else min(255, round((value - floor) * scale)) for value in range(256)]
    return rgb.point(channel * 3)


def trim_panel(image: Image.Image, threshold: int = 12, pad: int = 2) -> Image.Image:
    """Crop uniform background margins around a panel, preserving a small padding."""
    rgb = image.convert("RGB")
    corner = rgb.getpixel((0, 0))
    if not isinstance(corner, tuple) or len(corner) < 3:
        return rgb
    backdrop = Image.new("RGB", rgb.size, (corner[0], corner[1], corner[2]))
    diff = ImageChops.difference(rgb, backdrop).convert("L")
    mask = diff.point([255 if value > threshold else 0 for value in range(256)])
    bbox = mask.getbbox()
    if bbox is None:
        return rgb
    x0, y0, x1, y1 = bbox
    return rgb.crop((
        max(0, x0 - pad),
        max(0, y0 - pad),
        min(rgb.width, x1 + pad),
        min(rgb.height, y1 + pad),
    ))


def _render_header(title: str) -> Image.Image:
    """Render the slim pure-black top bar with outlined MedMLX wordmark and title."""
    wordmark_baseline = WORDMARK_TOP + WORDMARK_CAP
    wm_svg, _wm_width = make_brand.wordmark("dark", MARGIN, wordmark_baseline, WORDMARK_CAP)

    sans = make_brand.font("sans")
    title_cap = cap_height(sans, TITLE_SIZE, 400)
    _d, title_width = text_path(sans, title, TITLE_SIZE, wght=400)
    title_x = WIDTH - MARGIN - title_width
    title_baseline = WORDMARK_TOP + WORDMARK_CAP / 2 + title_cap / 2
    title_svg, _ = make_brand.text(title, title_x, title_baseline, TITLE_SIZE, make_brand.MUTED_ON_DARK)

    body = f'<rect width="{WIDTH}" height="{TOP_BAR_HEIGHT}" fill="#000000"/>{wm_svg}{title_svg}'
    svg = make_brand.svg_doc(WIDTH, TOP_BAR_HEIGHT, body, title)
    png = cairosvg.svg2png(bytestring=svg.encode())
    return Image.open(io.BytesIO(png)).convert("RGB")


def _paste_row(
    canvas: Image.Image,
    panels: Sequence[Image.Image],
    box: tuple[int, int, int, int],
    gap: int,
) -> None:
    x0, y0, x1, y1 = box
    box_w, box_h = x1 - x0, y1 - y0
    aspects = [panel.width / panel.height for panel in panels]
    total_gap = gap * (len(panels) - 1)
    height = max(1, int(min(box_h, (box_w - total_gap) / sum(aspects))))
    scaled = [
        panel.resize((max(1, round(height * aspect)), height), Image.Resampling.LANCZOS)
        for panel, aspect in zip(panels, aspects, strict=True)
    ]
    total_w = sum(panel.width for panel in scaled) + total_gap
    cursor_x = x0 + (box_w - total_w) // 2
    cursor_y = y0 + (box_h - height) // 2
    for panel in scaled:
        canvas.paste(panel, (cursor_x, cursor_y))
        cursor_x += panel.width + gap


def render_social_preview(
    title: str,
    panels: Sequence[Image.Image],
    *,
    gap: int = 28,
    rows: int = 1,
    row_gap: int = 18,
    trim: bool = False,
    zero_bg: int = 0,
) -> Image.Image:
    """Compose a 1280x640 Direction 1 social preview on pure black (#000000)."""
    if not panels:
        raise ValueError("At least one visual panel is required")
    if rows < 1:
        raise ValueError("rows must be at least 1")

    prepared: list[Image.Image] = []
    for panel in panels:
        current = panel.convert("RGB")
        if trim:
            current = trim_panel(current)
        if zero_bg > 0:
            current = zero_background(current, zero_bg)
        prepared.append(current)

    canvas = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    canvas.paste(_render_header(title), (0, 0))

    x0, y0, x1, y1 = MARGIN, TOP_BAR_HEIGHT, WIDTH - MARGIN, HEIGHT - BOTTOM_PAD
    per_row = math.ceil(len(prepared) / rows)
    chunks = [prepared[i : i + per_row] for i in range(0, len(prepared), per_row)]
    actual_rows = len(chunks)
    row_height = (y1 - y0 - row_gap * (actual_rows - 1)) // actual_rows
    for index, chunk in enumerate(chunks):
        top = y0 + index * (row_height + row_gap)
        _paste_row(canvas, chunk, (x0, top, x1, top + row_height), gap)
    return canvas


def write_social_preview(image: Image.Image, output: Path) -> int:
    """Write an optimized PNG and verify GitHub's 1280x640 and < 1 MB requirements."""
    if image.size != (WIDTH, HEIGHT):
        raise ValueError(f"Expected {(WIDTH, HEIGHT)} preview, got {image.size}")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    data = buffer.getvalue()
    size = len(data)
    if size >= MAX_BYTES:
        raise ValueError(f"{output} is {size} bytes, exceeding GitHub's 1 MB social preview limit")
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{output.name}.", dir=output.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        Path(tmp_name).replace(output)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return size


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("title", help="Clean display title shown top-right (e.g. 'TotalSegmentator')")
    parser.add_argument("panels", nargs="+", type=Path, help="One or more image panels to lay out below the top bar")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output PNG path")
    parser.add_argument("--gap", type=int, default=28, help="Horizontal gap between panels in pixels (default: 28)")
    parser.add_argument("--rows", type=int, default=1, help="Number of visual rows (default: 1)")
    parser.add_argument("--row-gap", type=int, default=18, help="Vertical gap between rows in pixels (default: 18)")
    parser.add_argument("--trim", action="store_true", help="Trim uniform dark margins around each panel")
    parser.add_argument("--zero-bg", type=int, default=0, help="Clamp dark backdrop values <= N cleanly to #000000")
    args = parser.parse_args(namespace=Arguments())

    with ExitStack() as stack:
        loaded = [stack.enter_context(Image.open(path)).convert("RGB") for path in args.panels]
        card = render_social_preview(
            args.title,
            loaded,
            gap=args.gap,
            rows=args.rows,
            row_gap=args.row_gap,
            trim=args.trim,
            zero_bg=args.zero_bg,
        )
    size = write_social_preview(card, args.output)
    print(f"wrote {args.output} ({size / 1e3:.1f} kB)")


if __name__ == "__main__":
    main()
