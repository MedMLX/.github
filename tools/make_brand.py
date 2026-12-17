"""Build the MedMLX brand assets in brand/.

    python tools/make_brand.py
        mark, lockups, avatar and profile banners

    python tools/make_brand.py social REPO "Description"
        social preview card for one repository

    python tools/make_brand.py social --org MedMLX [--private] [--out DIR]
        social preview cards for the organization's public repositories as listed by
        `gh repo list` (--private adds private ones); names starting with "." are skipped

Requires uharfbuzz, fonttools and cairosvg. IBM Plex (SIL Open Font License) is
downloaded into tools/.fonts/ on first run. All text is converted to outlines,
so the SVGs render the same without the fonts installed.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Literal, TypedDict, cast
from xml.sax.saxutils import escape

import cairosvg

sys.path.insert(0, str(Path(__file__).parent))
import phantom
from textpath import cap_height, text_path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "brand"
# Keep the profile and the Python package distinct on case-insensitive filesystems.
SOCIAL_ARTWORK = {
    ".github": "MedMLX.png",
    "MedMLX": "MedMLX.png",
    "biomedclip-mlx": "biomedclip-mlx.png",
    "biomedparse-mlx": "biomedparse-mlx.png",
    "fdg-pet-ct-mlx": "fdg-pet-ct-mlx.png",
    "flexible-unet-mlx": "flexible-unet-mlx.png",
    "flexray-mlx": "flexray-mlx.png",
    "lesiondiffusion-mlx": "lesiondiffusion-mlx.png",
    "lung-nodule-mlx": "lung-nodule-mlx.png",
    "med-vlm-mlx": "med-vlm-mlx.png",
    "medmlx": "medmlx-package.png",
    "medmlx.org": "medmlx.org.png",
    "medsam2-mlx": "medsam2-mlx.png",
    "merlin-mlx": "merlin-mlx.png",
    "mlx-generate-ctmr": "mlx-generate-ctmr.png",
    "mlx-radiomics": "mlx-radiomics.png",
    "mlx-reason-ct": "MLX-Reason-CT.png",
    "mlx-segment-ct": "mlx-segment-ct.png",
    "musclemap-mlx": "musclemap-mlx.png",
    "nninteractive-mlx": "nninteractive-mlx.png",
    "nnunet-mlx": "nnunet-mlx.png",
    "radimagenet-mlx": "radimagenet-mlx.png",
    "sam3-mlx": "sam3-mlx.png",
    "segresnet-mlx": "segresnet-mlx.png",
    "swin-unetr-mlx": "swin-unetr-mlx.png",
    "synthseg-mlx": "synthseg-mlx.png",
    "totalsegmentator-mlx": "totalsegmentator-mlx.png",
    "unest-mlx": "unest-mlx.png",
    "unigradicon-mlx": "unigradicon-mlx.png",
}
FONT_DIR = Path(__file__).parent / ".fonts"
FONT_COMMIT = "99c71a05dd6b9e1224bd42d3ecef52ad91f72f65"
FONT_URLS = {
    "sans": f"https://raw.githubusercontent.com/google/fonts/{FONT_COMMIT}/ofl/ibmplexsans/IBMPlexSans%5Bwdth,wght%5D.ttf",
    "mono": f"https://raw.githubusercontent.com/google/fonts/{FONT_COMMIT}/ofl/ibmplexmono/IBMPlexMono-Regular.ttf",
}
FONT_SHA256 = {
    "sans": "3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3",
    "mono": "6a3412f058c7d8dfd9170c41e85ade48e5156ecb89356110ca57a0a27734af46",
}

BLACK = "#0A0A0A"
GRAPHITE = "#262626"
CRIMSON = "#A51C30"
GRAY = "#D5D5D5"
SILVER = "#E5E5E5"
WHITE = "#FFFFFF"
MUTED_ON_DARK = "#A1A1A6"
MUTED_ON_LIGHT = "#6E6E73"
CT_LOW = "#141414"  # darkest CT gray on dark
CT_HIGH = "#ADADAD"  # brightest CT gray, kept below white so the mask stands out
PRINT_LOW = "#EDEDED"  # on light, the scan is printed as a negative: PRINT_LOW..PRINT_HIGH
PRINT_HIGH = "#8A8A8A"

type ThemeName = Literal["dark", "light"]
type FontKind = Literal["sans", "mono"]


class Theme(TypedDict):
    bg: str
    fg: str
    muted: str
    accent: str
    on: str
    center: str
    off: str
    air: tuple[str, float]
    scan: tuple[str, str]


class Repository(TypedDict):
    name: str
    description: str | None


class ListedRepository(Repository):
    visibility: str


class Arguments(argparse.Namespace):
    cmd: str | None
    repo: str | None
    description: str
    org: str | None
    private: bool
    out: Path
    footer: str | None


THEMES: dict[ThemeName, Theme] = {
    "dark": Theme(bg=BLACK, fg=WHITE, muted=MUTED_ON_DARK, accent=WHITE,
                 on=WHITE, center=GRAY, off=GRAPHITE, air=(WHITE, 0.05), scan=(CT_LOW, CT_HIGH)),
    "light": Theme(bg=WHITE, fg=BLACK, muted=MUTED_ON_LIGHT, accent=BLACK,
                  on=BLACK, center=GRAY, off=SILVER, air=(BLACK, 0.04), scan=(PRINT_LOW, PRINT_HIGH)),
}

# Mark geometry, in a 100-unit tile: a 3x3 voxel grid whose plus-shaped cells are
# the mask and whose center cell is the voxel in focus.
PAD, GAP, RR = 20.0, 3.5, 2.4
CELL = (100 - 2 * PAD - 2 * GAP) / 3
GRID = 100 - 2 * PAD  # 60


def font(kind: FontKind) -> str:
    """Return the path of the IBM Plex font file, downloading it on first use.

    The file is cached in ``tools/.fonts/``; the first call needs network access.
    Downloads verify the pinned SHA-256 digest and replace the target atomically.
    """
    path = FONT_DIR / FONT_URLS[kind].rsplit("/", 1)[1].replace("%5B", "[").replace("%5D", "]")
    expected = FONT_SHA256[kind]
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() == expected:
            return str(path)
        raise ValueError(f"Cached font {path} failed SHA-256 verification")
    FONT_DIR.mkdir(exist_ok=True)
    with urllib.request.urlopen(FONT_URLS[kind], timeout=30) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Downloaded font {FONT_URLS[kind]} failed SHA-256 verification")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=FONT_DIR)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        Path(tmp_name).replace(path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return str(path)


def num(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def svg_doc(w: float, h: float, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{num(w)}" height="{num(h)}" viewBox="0 0 {num(w)} {num(h)}" role="img">'
            f"<title>{escape(title)}</title>{body}</svg>\n")


def write(name: str, svg: str, png_scale: float | None = None) -> None:
    """Write an SVG and optionally a PNG under ``brand/``, replacing existing files.

    SVG is written only when ``name`` ends in ``.svg``. A truthy ``png_scale``
    renders the supplied SVG to the same path with a ``.png`` suffix, scaled
    from its declared size. Parent directories are created as needed.
    """
    OUT.mkdir(exist_ok=True)
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if name.endswith(".svg"):
        path.write_text(svg)
    if png_scale:
        png = path.with_suffix(".png")
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(png), scale=png_scale)
    print("wrote", path.relative_to(ROOT) if name.endswith(".svg") else path.with_suffix(".png").relative_to(ROOT))


# Mark and wordmark

def glyph(theme: ThemeName, x: float, y: float, size: float) -> str:
    """The 3x3 voxel grid, drawn into a size x size box at (x, y)."""
    t = THEMES[theme]
    s = size / GRID
    out: list[str] = []
    for i in range(3):
        for j in range(3):
            if i == j == 1:
                fill = t["center"]
            elif i == 1 or j == 1:
                fill = t["on"]
            else:
                fill = t["off"]
            out.append(f'<rect x="{num(x + j * (CELL + GAP) * s)}" y="{num(y + i * (CELL + GAP) * s)}" '
                       f'width="{num(CELL * s)}" height="{num(CELL * s)}" rx="{num(RR * s)}" fill="{fill}"/>')
    return "".join(out)


def wordmark(theme: ThemeName, x: float, baseline: float, cap: float) -> tuple[str, float]:
    """Draw crimson Med, themed ML, and the reference MLX gray X."""
    sans = font("sans")
    size = cap / cap_height(sans, 1, 600)
    tracking = -0.01
    paths: list[str] = []
    width = 0.0
    for label, fill in (("Med", CRIMSON), ("ML", THEMES[theme]["fg"]), ("X", GRAY)):
        if paths:
            width += tracking * size
        d, w = text_path(sans, label, size, wght=600, tracking=tracking, x=x + width, y=baseline)
        paths.append(f'<path d="{d}" fill="{fill}"/>')
        width += w
    return "".join(paths), width


def lockup(theme: ThemeName, x: float, y: float, hm: float) -> tuple[str, float]:
    """Mark plus wordmark. (x, y) is the top left of the mark; returns (svg, width)."""
    cap = hm / 1.45
    gap = 0.34 * hm
    word, w = wordmark(theme, x + hm + gap, y + hm / 2 + cap / 2, cap)
    return glyph(theme, x, y, hm) + word, hm + gap + w


def text(
    s: str, x: float, y: float, size: float, fill: str, kind: FontKind = "sans",
    wght: float = 400, tracking: float = 0.0,
) -> tuple[str, float]:
    """Return an SVG path for ``s`` with its baseline at ``(x, y)`` and its advance width."""
    d, w = text_path(font(kind), s, size, wght=wght, tracking=tracking, x=x, y=y)
    return f'<path d="{d}" fill="{fill}"/>', w


def wrap(s: str, size: float, max_w: float, wght: float = 400) -> list[str]:
    """Greedily break ``s`` into lines no wider than ``max_w`` in the sans font.

    A single word wider than ``max_w`` stays on its own line.
    """
    lines: list[str] = []
    cur = ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and text_path(font("sans"), trial, size, wght=wght)[1] > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


# Voxel CT slice

def _mix(a: str, b: str, t: float) -> str:
    channels_a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    channels_b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * t):02X}" for p, q in zip(channels_a, channels_b))


def _smooth(e0: float, e1: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def voxel_field(
    theme: ThemeName, w: float, h: float, pitch: float, body_cx: float, body_cy: float,
    body_w: float, air_fade: tuple[float, float, float] | None = None,
) -> str:
    """Return SVG elements for a synthetic voxel grid over the requested area.

    ``body_cx`` and ``body_cy`` position the phantom center; ``body_w`` and
    ``pitch`` determine its scale and grid spacing. The liver mask overlays the
    scan; its rounded centroid and in-mask neighbors form the focus mark.
    ``air_fade``, if given, is (x0, x1, floor): empty voxels fade from ``floor``
    opacity left of x0 to full opacity right of x1, keeping text areas quiet.
    """
    t = THEMES[theme]
    gap = max(2.0, pitch * 0.16)
    size = pitch - gap
    cols, rows = int(w // pitch) + 1, int(h // pitch) + 1
    x0 = (w - cols * pitch) / 2 + gap / 2
    y0 = (h - rows * pitch) / 2 + gap / 2
    voxel = 1.88 / (body_w / pitch)
    vals, mask = phantom.sample(cols, rows, (body_cx - x0) / pitch, (body_cy - y0) / pitch, voxel)

    mr = [(r, c) for r in range(rows) for c in range(cols) if mask[r][c]]
    focus = (round(sum(r for r, _ in mr) / len(mr)), round(sum(c for _, c in mr) / len(mr))) if mr else None
    arms: set[tuple[int, int]] = {(focus[0] + dr, focus[1] + dc) for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))} if focus else set()

    groups: dict[tuple[int, str, float], list[tuple[int, int]]] = {}

    def put(fill: str, op: float, r: int, c: int, layer: int = 0) -> None:
        groups.setdefault((layer, fill, op), []).append((c, r))

    air_fill, air_op = t["air"]
    for r in range(rows):
        for c in range(cols):
            v = vals[r][c]
            if v is None:
                op = air_op
                if air_fade:
                    fx0, fx1, floor = air_fade
                    op *= floor + (1 - floor) * _smooth(fx0, fx1, x0 + c * pitch)
                put(air_fill, round(op, 3), r, c)
                continue
            put(_mix(*t["scan"], round(v * 24) / 24), 1, r, c)
            if not mask[r][c]:
                continue
            if (r, c) == focus:
                put(t["center"], 1, r, c, layer=2)
            elif (r, c) in arms:
                put(t["on"], 1, r, c, layer=1)
            else:
                edge = any(not (0 <= r + dr < rows and 0 <= c + dc < cols and mask[r + dr][c + dc])
                           for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)))
                put(t["on"], 0.9 if edge else 0.5, r, c, layer=1)

    out = [f'<defs><rect id="v" width="{num(size)}" height="{num(size)}" rx="{num(size * 0.14)}"/></defs>']
    # scan voxels first, then the mask overlay, then the focus voxel on top
    for key in sorted(groups, key=lambda k: k[0]):
        _, fill, op = key
        uses = "".join(f'<use xlink:href="#v" x="{num(x0 + c * pitch)}" y="{num(y0 + r * pitch)}"/>'
                       for c, r in groups[key])
        opacity = "" if op == 1 else f' fill-opacity="{op}"'
        out.append(f'<g fill="{fill}"{opacity}>{uses}</g>')
    return "".join(out)


# Assets

def build_avatar() -> None:
    """Write the stacked wordmark with clear space for circular avatar crops."""
    sans = font("sans")
    size = 110 / cap_height(sans, 1, 600)
    tracking = -0.01
    parts = (("ML", BLACK), ("X", GRAY))
    widths = [text_path(sans, label, size, wght=600, tracking=tracking)[1] for label, _ in parts]
    width = sum(widths) + tracking * size
    top = (512 - 110 - 32 - 110) / 2
    body = [f'<rect width="512" height="512" fill="{WHITE}"/>']
    med_width = text_path(sans, "Med", size, wght=600, tracking=tracking)[1]
    body.append(text("Med", (512 - med_width) / 2, top + 110, size, CRIMSON,
                     wght=600, tracking=tracking)[0])
    x = (512 - width) / 2
    for (label, fill), advance in zip(parts, widths):
        body.append(text(label, x, 512 - top, size, fill, wght=600, tracking=tracking)[0])
        x += advance + tracking * size
    write("avatar.svg", svg_doc(512, 512, "".join(body), "MedMLX"), png_scale=2)


def build_github_avatar() -> None:
    """Write the horizontal wordmark with space for GitHub's circular crop."""
    cap = 72.0
    logo, width = wordmark("dark", 0, 0, cap)
    x = (512 - width) / 2
    baseline = (512 + cap) / 2
    body = (f'<rect width="512" height="512" fill="{BLACK}"/>'
            f'<g transform="translate({num(x)} {num(baseline)})">{logo}</g>')
    write("github-avatar.svg", svg_doc(512, 512, body, "MedMLX"), png_scale=2)


def build_marks() -> None:
    tile = (f'<rect width="100" height="100" rx="22" fill="{BLACK}"/>' + glyph("dark", PAD, PAD, GRID))
    write("mark.svg", svg_doc(100, 100, tile, "MedMLX"), png_scale=5.12)
    for theme in THEMES:
        write(f"mark-on-{theme}.svg", svg_doc(GRID, GRID, glyph(theme, 0, 0, GRID), "MedMLX"))
    build_avatar()
    for theme in THEMES:
        body, w = lockup(theme, 0, 0, 120)
        write(f"lockup-on-{theme}.svg", svg_doc(w, 120, body, "MedMLX"), png_scale=2)


def build_banners() -> None:
    """Write profile banners with a horizontal wordmark and synthetic CT image."""
    W, H, R = 1600, 480, 28
    for theme, t in THEMES.items():
        sub_fill = GRAY if theme == "dark" else "#48484D"
        sec_fill = "#C4C4C9" if theme == "dark" else "#48484D"
        body = [f'<clipPath id="r"><rect width="{W}" height="{H}" rx="{R}"/></clipPath>',
                f'<rect width="{W}" height="{H}" rx="{R}" fill="{t["bg"]}"/>',
                f'<g clip-path="url(#r)">{voxel_field(theme, W, H, 18, 1250, 240, 620, air_fade=(540, 1000, 0.08))}</g>']
        logo, _ = wordmark(theme, 96, 206, 82)
        body.extend([
            logo,
            text("Native medical imaging models", 96, 276, 31, t["fg"])[0],
            text("on Apple Silicon", 96, 317, 31, sec_fill)[0],
            text("segmentation · detection · synthesis · vision-language · radiomics",
                 96, 370, 16, sub_fill, kind="mono")[0],
        ])

        write(f"banner-{theme}.svg", svg_doc(W, H, "".join(body), "MedMLX: native medical imaging models on Apple Silicon"),
              png_scale=1)


def artwork_key(name: str) -> str:
    """Match GitHub's repository casing while preserving the organization alias."""
    return name if name == "MedMLX" else name.lower()


def social_card(
    name: str, description: str | None, path: Path, theme: ThemeName = "dark",
    footer: str | None = None,
) -> None:
    """Render a 1280 x 640 repository social preview card to ``path`` as a PNG.

    The default previews use original artwork where available. Generated
    repository cards show the title and up to three lines of description.
    Set ``footer`` to add a short line of text to a generated card.
    Creates parent directories and replaces an existing PNG.
    """
    key = artwork_key(name)
    if key in SOCIAL_ARTWORK and theme == "dark" and footer is None:
        artwork = OUT / "social" / SOCIAL_ARTWORK[key]
        if path.resolve() != artwork.resolve():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(artwork, path)
        return

    target = path.resolve()
    reserved = {file.casefold() for file in SOCIAL_ARTWORK.values()} | {"profile.png"}
    if target.parent == (OUT / "social").resolve() and target.name.casefold() in reserved:
        raise ValueError("use --out DIR to preserve the original artwork")

    W, H = 1280, 640
    t = THEMES[theme]
    body = [f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>',
            voxel_field(theme, W, H, 20, 1135, 330, 660, air_fade=(560, 860, 0.2))]
    if name == "MedMLX":
        mark, _ = lockup(theme, 72, 196, 120)
        body.append(mark)
        body.append(text("Native medical imaging models", 76, 410, 36, t["muted"])[0])
        body.append(text("on Apple Silicon", 76, 456, 36, t["muted"])[0])
    else:
        mark, _ = lockup(theme, 72, 64, 44)
        body.append(mark)
        size = 80
        while size > 40 and text_path(font("sans"), name, size, wght=600, tracking=-0.01)[1] > 660:
            size -= 2
        body.append(text(name, 70, 300, size, t["fg"], wght=600, tracking=-0.01)[0])
        for k, line in enumerate(wrap(description or "", 30, 640)[:3]):
            body.append(text(line, 72, 300 + 66 + k * 42, 30, t["muted"])[0])
    if footer:
        body.append(text(footer, 72, 572, 22, t["accent"], kind="mono")[0])
    svg = svg_doc(W, H, "".join(body), name)
    path.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(path))
    print("wrote", path)


def build_all() -> None:
    build_marks()
    build_github_avatar()
    build_banners()


def main() -> None:
    """Build all assets, or the social cards selected on the command line."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("social", help="build repository social preview cards")
    s.add_argument("repo", nargs="?")
    s.add_argument("description", nargs="?", default="")
    s.add_argument("--org", help="build a card for every repository in this GitHub organization")
    s.add_argument("--private", action="store_true", help="include private repositories with --org")
    s.add_argument("--out", type=Path, default=OUT / "social")
    s.add_argument("--footer", help="add text at the bottom of the generated card")
    a = p.parse_args(namespace=Arguments())
    if a.cmd != "social":
        build_all()
        return
    if a.org:
        try:
            res = subprocess.run(["gh", "repo", "list", a.org, "--limit", "500", "--json", "name,description,visibility"],
                                 capture_output=True, text=True, check=True)
        except FileNotFoundError:
            p.error("social --org requires the GitHub CLI (`gh`) on PATH")
        # gh returns these fields because they are requested explicitly above.
        repos: list[Repository] = [r for r in cast(list[ListedRepository], json.loads(res.stdout))
                 if (a.private or r["visibility"] == "PUBLIC") and not r["name"].startswith(".")]
    elif a.repo:
        repos = [{"name": a.repo, "description": a.description}]
    else:
        p.error("social needs REPO or --org")
    for r in repos:
        name = r["name"]
        filename = SOCIAL_ARTWORK.get(artwork_key(name), f"{name}.png")
        try:
            social_card(name, r["description"], a.out / filename, footer=a.footer)
        except ValueError as error:
            p.error(str(error))


if __name__ == "__main__":
    main()
