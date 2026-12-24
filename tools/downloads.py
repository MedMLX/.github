#!/usr/bin/env python3
"""Collect MedMLX download counts across PyPI, Hugging Face and GitHub Releases.

Runs with the Python standard library only. Prints a summary table and, when
``--out-dir`` is given, writes Shields.io endpoint JSON badges, cumulative daily
PyPI history, ``summary.json``, and a breakdown ``README.md``.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Literal, cast

ORG = "MedMLX"
BADGE_COLOR = "brightgreen"
BADGE_HEX_COLOR = "#4c1"
BADGE_CACHE_SECONDS = 3600
USER_AGENT = "medmlx-downloads-badges"

ReleaseFilter = Literal["all", "exclude_core", "core_only"]


@dataclass(frozen=True)
class RepoSpec:
    slug: str
    github_repo: str | None
    pypi: str
    hf_repos: tuple[str, ...] = ()
    release_filter: ReleaseFilter = "all"
    include_in_org_total: bool = True


@dataclass(frozen=True)
class RepoCounts:
    slug: str
    github_repo: str | None
    pypi_package: str
    hf_repos: tuple[str, ...]
    pypi_total: int
    pypi_30d: int
    hf_total: int
    hf_30d: int
    github_releases: int
    include_in_org_total: bool

    @property
    def total(self) -> int:
        return self.pypi_total + self.hf_total + self.github_releases


@dataclass(frozen=True)
class HfModelCounts:
    downloads_30d: int
    downloads_all_time: int


REPOS: tuple[RepoSpec, ...] = (
    RepoSpec("medmlx", "medmlx", "medmlx", (), release_filter="exclude_core"),
    RepoSpec(
        "medmlx-core",
        "medmlx",
        "medmlx-core",
        (),
        release_filter="core_only",
        include_in_org_total=False,
    ),
    RepoSpec("biomedclip-mlx", None, "biomedclip-mlx", ("MedMLX/biomedclip-mlx",)),
    RepoSpec("biomedparse-mlx", "biomedparse-mlx", "biomedparse-mlx", ("MedMLX/biomedparse-v2-mlx",)),
    RepoSpec("fdg-pet-ct-mlx", "fdg-pet-ct-mlx", "fdg-pet-ct-mlx", ()),
    RepoSpec(
        "flexible-unet-mlx",
        "flexible-unet-mlx",
        "flexible-unet-mlx",
        ("MedMLX/flexible-unet-effnetb2-mlx",),
    ),
    RepoSpec("flexray-mlx", "flexray-mlx", "flexray-mlx", ("MedMLX/flexray-mlx",)),
    RepoSpec(
        "lesiondiffusion-mlx",
        "lesiondiffusion-mlx",
        "lesiondiffusion-mlx",
        ("MedMLX/lesiondiffusion-mlx",),
    ),
    RepoSpec(
        "lung-nodule-mlx",
        "lung-nodule-mlx",
        "lung-nodule-mlx",
        ("MedMLX/retinanet-lung-nodule-mlx",),
    ),
    RepoSpec("med-vlm-mlx", "med-vlm-mlx", "med-vlm-mlx", ()),
    RepoSpec(
        "medsam2-mlx",
        "medsam2-mlx",
        "medsam2-mlx",
        ("MedMLX/medsam2-mlx", "MedMLX/medsam2-ct-lesion-mlx"),
    ),
    RepoSpec(
        "mlx-generate-ctmr",
        "mlx-generate-ctmr",
        "mlx-generate-ctmr",
        ("MedMLX/mlx-generate-ctmr",),
    ),
    RepoSpec("mlx-radiomics", "mlx-radiomics", "mlxradiomics", ()),
    RepoSpec("mlx-reason-ct", "mlx-reason-ct", "mlx-reason-ct", ("MedMLX/MLX-Reason-CT",)),
    RepoSpec(
        "mlx-segment-ct",
        "mlx-segment-ct",
        "mlx-segment-ct",
        ("MedMLX/vista3d-ct-mlx", "MedMLX/vista3d-ctmr-mlx"),
    ),
    RepoSpec("musclemap-mlx", "musclemap-mlx", "musclemap-mlx", ("MedMLX/musclemap-mlx",)),
    RepoSpec("nninteractive-mlx", "nninteractive-mlx", "nninteractive-mlx", ("MedMLX/nninteractive-mlx",)),
    RepoSpec(
        "nnunet-mlx",
        "nnunet-mlx",
        "nnunet-mlx",
        (
            "MedMLX/nnunet-autopet-mlx",
            "MedMLX/nnunet-brats-mlx",
            "MedMLX/nnunet-liver-mlx",
            "MedMLX/nnunet-pancreas-mlx",
            "MedMLX/siam",
        ),
    ),
    RepoSpec("merlin-mlx", "merlin-mlx", "merlin-mlx", ("MedMLX/merlin",)),
    RepoSpec("radimagenet-mlx", "radimagenet-mlx", "radimagenet-mlx", ("MedMLX/radimagenet-mlx",)),
    RepoSpec("sam3-mlx", "sam3-mlx", "sam3-mlx", ("MedMLX/sam3-interactive",)),
    RepoSpec(
        "segresnet-mlx",
        "segresnet-mlx",
        "segresnet-mlx",
        ("MedMLX/segresnet-renal-cect-mlx",),
    ),
    RepoSpec("swin-unetr-mlx", "swin-unetr-mlx", "swin-unetr-mlx", ("MedMLX/swin-unetr-mlx",)),
    RepoSpec("synthseg-mlx", "synthseg-mlx", "synthseg-mlx", ("MedMLX/synthseg-mlx",)),
    RepoSpec(
        "totalsegmentator-mlx",
        "totalsegmentator-mlx",
        "totalsegmentator-mlx",
        ("MedMLX/totalsegmentator-mlx",),
    ),
    RepoSpec("unest-mlx", "unest-mlx", "unest-mlx", ("MedMLX/unest-renal-ct-mlx",)),
    RepoSpec("unigradicon-mlx", "unigradicon-mlx", "unigradicon-mlx", ("MedMLX/unigradicon-mlx",)),
)


def _require_dict(value: object, context: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f"Expected JSON object in {context}, got {type(value).__name__}")
    raw = cast("dict[object, object]", value)
    if not all(isinstance(key, str) for key in raw):
        raise ValueError(f"Expected string keys in {context}")
    return cast("dict[str, object]", raw)


def _require_list(value: object, context: str) -> list[object]:
    if not isinstance(value, list):
        raise TypeError(f"Expected JSON array in {context}, got {type(value).__name__}")
    return cast("list[object]", value)


def _require_str(value: object, context: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise TypeError(f"Expected string in {context}, got {type(value).__name__}")
    if not allow_empty and not value:
        raise ValueError(f"Expected nonempty string in {context}")
    return value


def _require_nonneg_int(
    value: object, context: str, *, allow_none: bool = False
) -> int:
    if value is None and allow_none:
        return 0
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"Expected integer in {context}, got {value!r}")
    if value < 0:
        raise ValueError(f"Expected non-negative integer in {context}, got {value!r}")
    return value


def format_count(count: int) -> str:
    """Format an integer download count cleanly for a compact Shields.io badge."""
    if count < 0:
        raise ValueError(f"download count must be non-negative: {count}")
    if count < 1_000:
        return str(count)
    if count < 1_000_000:
        scaled = round(count / 1_000, 1)
        if scaled >= 1_000:
            return "1M"
        text = f"{scaled:.1f}".rstrip("0").rstrip(".")
        return f"{text}k"
    scaled = round(count / 1_000_000, 1)
    text = f"{scaled:.1f}".rstrip("0").rstrip(".")
    return f"{text}M"


def make_badge_payload(
    count: int,
    *,
    label: str = "Downloads",
    color: str = BADGE_COLOR,
) -> dict[str, object]:
    """Build a Shields.io endpoint badge payload."""
    return {
        "schemaVersion": 1,
        "label": label,
        "message": format_count(count),
        "color": color,
        "cacheSeconds": BADGE_CACHE_SECONDS,
    }


def _approx_text_width(text: str) -> int:
    """Estimate Verdana 11px width in pixels, matching Shields.io flat badge padding."""
    width = 0.0
    for ch in text:
        if ch in "ilI1.,:|!":
            width += 4.2
        elif ch in "mwMW":
            width += 9.5
        elif ch.isupper():
            width += 7.6
        elif ch.isdigit():
            width += 6.6
        elif ch == " ":
            width += 3.8
        else:
            width += 6.2
    return max(round(width), 10)


def render_badge_svg(
    count: int,
    *,
    label: str = "Downloads",
    color: str = BADGE_HEX_COLOR,
) -> str:
    """Render a self-contained 20px Shields-style flat SVG badge."""
    message = format_count(count)
    label_text_w = _approx_text_width(label)
    value_text_w = _approx_text_width(message)
    left_w = label_text_w + 12
    right_w = value_text_w + 12
    total_w = left_w + right_w

    left_x = left_w * 5 + 5
    right_x = (left_w + right_w / 2) * 10 - 5
    esc_label = html.escape(label)
    esc_message = html.escape(message)
    aria = html.escape(f"{label}: {message}")

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="20" '
        f'role="img" aria-label="{aria}">'
        f"<title>{aria}</title>"
        '<linearGradient id="s" x2="0" y2="100%">'
        '<stop offset="0" stop-color="#bbb" stop-opacity=".1"/>'
        '<stop offset="1" stop-opacity=".1"/>'
        "</linearGradient>"
        f'<clipPath id="r"><rect width="{total_w}" height="20" rx="3" fill="#fff"/></clipPath>'
        '<g clip-path="url(#r)">'
        f'<rect width="{left_w}" height="20" fill="#555"/>'
        f'<rect x="{left_w}" width="{right_w}" height="20" fill="{html.escape(color)}"/>'
        f'<rect width="{total_w}" height="20" fill="url(#s)"/>'
        "</g>"
        '<g fill="#fff" text-anchor="middle" '
        'font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        'text-rendering="geometricPrecision" font-size="110">'
        f'<text aria-hidden="true" x="{left_x:.0f}" y="150" fill="#010101" '
        f'fill-opacity=".3" transform="scale(.1)" textLength="{label_text_w * 10}">{esc_label}</text>'
        f'<text x="{left_x:.0f}" y="140" transform="scale(.1)" fill="#fff" '
        f'textLength="{label_text_w * 10}">{esc_label}</text>'
        f'<text aria-hidden="true" x="{right_x:.0f}" y="150" fill="#010101" '
        f'fill-opacity=".3" transform="scale(.1)" textLength="{value_text_w * 10}">{esc_message}</text>'
        f'<text x="{right_x:.0f}" y="140" transform="scale(.1)" fill="#fff" '
        f'textLength="{value_text_w * 10}">{esc_message}</text>'
        "</g>"
        "</svg>\n"
    )


def _http_get_json(
    url: str,
    *,
    headers: Mapping[str, str] | None = None,
    retries: int = 3,
    sleep: Callable[[float], None] = time.sleep,
) -> object:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    last_error: Exception | None = None
    for attempt in range(retries):
        request = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return cast(object, json.loads(response.read().decode("utf-8")))
        except urllib.error.HTTPError as error:
            last_error = error
            if error.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                retry_after = error.headers.get("Retry-After") if error.headers else None
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 2.0 ** attempt
                sleep(min(delay, 30.0))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            last_error = error
            if attempt + 1 < retries:
                sleep(2.0 ** attempt)
                continue
            raise
    assert last_error is not None
    raise last_error


def resolve_github_token() -> str:
    env_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if env_token:
        return env_token
    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def fetch_hf_counts(
    get_json: Callable[[str, Mapping[str, str] | None], object],
) -> dict[str, HfModelCounts]:
    """Fetch 30-day and all-time download counts for every public MedMLX HF repo."""
    url = (
        f"https://huggingface.co/api/models?author={ORG}"
        "&expand[]=downloads&expand[]=downloadsAllTime&limit=200"
    )
    payload = _require_list(get_json(url, None), "Hugging Face models response")
    counts: dict[str, HfModelCounts] = {}
    for raw in payload:
        entry = _require_dict(raw, "Hugging Face model entry")
        model_id = _require_str(entry.get("id"), "Hugging Face model id")
        counts[model_id] = HfModelCounts(
            downloads_30d=_require_nonneg_int(
                entry.get("downloads"), f"{model_id} downloads", allow_none=True
            ),
            downloads_all_time=_require_nonneg_int(
                entry.get("downloadsAllTime"),
                f"{model_id} downloadsAllTime",
                allow_none=True,
            ),
        )
    return counts


def fetch_github_release_downloads(
    github_repo: str,
    get_json: Callable[[str, Mapping[str, str] | None], object],
    *,
    github_token: str = "",
) -> tuple[int, int]:
    """Return ``(non_core_downloads, core_downloads)`` across all releases of a repo."""
    headers: dict[str, str] = {"X-GitHub-Api-Version": "2022-11-28"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    non_core = 0
    core = 0
    page = 1
    while True:
        url = f"https://api.github.com/repos/{ORG}/{github_repo}/releases?per_page=100&page={page}"
        releases = _require_list(
            get_json(url, headers), f"GitHub releases for {ORG}/{github_repo}"
        )
        if not releases:
            break
        for raw_rel in releases:
            rel = _require_dict(raw_rel, f"GitHub release entry for {github_repo}")
            tag_name = _require_str(
                rel.get("tag_name"),
                f"GitHub release tag_name for {github_repo}",
                allow_empty=True,
            )
            assets = _require_list(
                rel.get("assets"), f"GitHub release assets for {github_repo}:{tag_name}"
            )
            rel_total = sum(
                _require_nonneg_int(
                    _require_dict(asset, f"GitHub asset in {github_repo}:{tag_name}").get(
                        "download_count"
                    ),
                    f"GitHub asset download_count in {github_repo}:{tag_name}",
                )
                for asset in assets
            )
            if tag_name.startswith("core-v"):
                core += rel_total
            else:
                non_core += rel_total
        if len(releases) < 100:
            break
        page += 1
    return non_core, core


def fetch_pypi_daily(
    package: str,
    get_json: Callable[[str, Mapping[str, str] | None], object],
) -> dict[str, int]:
    """Fetch daily non-mirror PyPI download rows from pypistats.org."""
    url = f"https://pypistats.org/api/packages/{package}/overall?mirrors=false"
    payload = _require_dict(get_json(url, None), f"PyPI Stats response for {package}")
    daily: dict[str, int] = {}
    for raw_row in _require_list(payload.get("data"), f"PyPI Stats data for {package}"):
        row = _require_dict(raw_row, f"PyPI Stats row for {package}")
        raw_category = row.get("category")
        if raw_category is not None:
            category = _require_str(
                raw_category, f"PyPI Stats category for {package}", allow_empty=True
            )
            if category and category != "without_mirrors":
                continue
        day = _require_str(row.get("date"), f"PyPI Stats date for {package}")
        daily[day] = _require_nonneg_int(
            row.get("downloads"), f"PyPI Stats downloads for {package} on {day}"
        )
    return daily


def merge_pypi_history(
    existing: Mapping[str, Mapping[str, int]],
    fresh: Mapping[str, Mapping[str, int]],
) -> dict[str, dict[str, int]]:
    """Merge daily PyPI counts without losing dates older than pypistats's 180-day window."""
    merged: dict[str, dict[str, int]] = {}
    all_packages = sorted(set(existing) | set(fresh))
    for pkg in all_packages:
        days: dict[str, int] = dict(existing.get(pkg, {}))
        for day, count in fresh.get(pkg, {}).items():
            prev = days.get(day, 0)
            days[day] = max(prev, count)
        merged[pkg] = dict(sorted(days.items()))
    return merged


def sum_recent_days(daily: Mapping[str, int], *, through: date, window_days: int = 30) -> int:
    """Count downloads in the last complete UTC calendar days, including ``through``."""
    start = (through - timedelta(days=window_days - 1)).isoformat()
    end = through.isoformat()
    return sum(count for day, count in daily.items() if start <= day <= end)


def load_pypi_history(path: Path) -> dict[str, dict[str, int]]:
    """Load persisted daily PyPI download history if it exists."""
    if not path.is_file():
        return {}
    raw = _require_dict(json.loads(path.read_text(encoding="utf-8")), f"PyPI history {path}")
    result: dict[str, dict[str, int]] = {}
    for pkg, raw_days in raw.items():
        day_map = _require_dict(raw_days, f"PyPI history for {pkg}")
        result[pkg] = {
            day: _require_nonneg_int(count, f"PyPI history {pkg} on {day}")
            for day, count in sorted(day_map.items())
        }
    return result


def collect_all(
    *,
    specs: Sequence[RepoSpec] = REPOS,
    existing_history: Mapping[str, Mapping[str, int]] | None = None,
    get_json: Callable[[str, Mapping[str, str] | None], object] | None = None,
    github_token: str = "",
    pypi_pause_seconds: float = 0.25,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[list[RepoCounts], dict[str, dict[str, int]], dict[str, HfModelCounts]]:
    """Collect download metrics across PyPI, Hugging Face and GitHub Releases."""
    fetcher: Callable[[str, Mapping[str, str] | None], object]
    if get_json is None:
        def _default_get(url: str, headers: Mapping[str, str] | None) -> object:
            return _http_get_json(url, headers=headers, sleep=sleep)
        fetcher = _default_get
    else:
        fetcher = get_json

    hf_counts = fetch_hf_counts(fetcher)

    abort = threading.Event()

    def release_counts() -> dict[str, tuple[int, int]]:
        # Some public packages and weights have no public GitHub repository.
        repositories = dict.fromkeys(
            spec.github_repo for spec in specs if spec.github_repo is not None
        )
        counts: dict[str, tuple[int, int]] = {}
        for repo in repositories:
            if abort.is_set():
                break
            counts[repo] = fetch_github_release_downloads(
                repo, fetcher, github_token=github_token
            )
        return counts

    # Overlap independent hosts. Each host still receives one request at a time.
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        releases = pool.submit(release_counts)
        fresh_pypi: dict[str, dict[str, int]] = {}
        prior = existing_history or {}
        for idx, spec in enumerate(specs):
            if idx > 0 and pypi_pause_seconds > 0:
                sleep(pypi_pause_seconds)
            try:
                fresh_pypi[spec.pypi] = fetch_pypi_daily(spec.pypi, fetcher)
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
                if spec.pypi in prior:
                    print(
                        f"warning: keeping cached PyPI history for {spec.pypi}: {error}",
                        file=sys.stderr,
                    )
                elif isinstance(error, urllib.error.HTTPError) and error.code == 404:
                    # PyPI Stats may not list a first release until the next daily import.
                    raw_project = fetcher(
                        f"https://pypi.org/pypi/{spec.pypi}/json", None
                    )
                    if not isinstance(raw_project, dict):
                        raise
                    project = cast("dict[str, object]", raw_project)
                    raw_info = project.get("info")
                    if (
                        not isinstance(raw_info, dict)
                        or cast("dict[str, object]", raw_info).get("name") != spec.pypi
                        or not project.get("urls")
                    ):
                        raise
                    print(f"Waiting for PyPI Stats to list {spec.pypi}", file=sys.stderr)
                else:
                    raise
        gh_cache = releases.result()
    except BaseException:
        abort.set()
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    else:
        pool.shutdown(wait=True)

    merged_history = merge_pypi_history(prior, fresh_pypi)

    through = datetime.now(UTC).date() - timedelta(days=1)
    mapped_hf: set[str] = set()
    rows: list[RepoCounts] = []
    for spec in specs:
        mapped_hf.update(spec.hf_repos)
        daily = merged_history.get(spec.pypi, {})
        pypi_total = sum(daily.values())
        pypi_30d = sum_recent_days(daily, through=through)

        hf_total = sum(
            hf_counts[repo].downloads_all_time for repo in spec.hf_repos if repo in hf_counts
        )
        hf_30d = sum(
            hf_counts[repo].downloads_30d for repo in spec.hf_repos if repo in hf_counts
        )

        non_core_gh, core_gh = (
            gh_cache[spec.github_repo] if spec.github_repo is not None else (0, 0)
        )
        if spec.release_filter == "core_only":
            gh_total = core_gh
        elif spec.release_filter == "exclude_core":
            gh_total = non_core_gh
        else:
            gh_total = non_core_gh + core_gh

        rows.append(
            RepoCounts(
                slug=spec.slug,
                github_repo=spec.github_repo,
                pypi_package=spec.pypi,
                hf_repos=spec.hf_repos,
                pypi_total=pypi_total,
                pypi_30d=pypi_30d,
                hf_total=hf_total,
                hf_30d=hf_30d,
                github_releases=gh_total,
                include_in_org_total=spec.include_in_org_total,
            )
        )

    unmapped_hf = {
        repo: counts for repo, counts in sorted(hf_counts.items()) if repo not in mapped_hf
    }
    return rows, merged_history, unmapped_hf


def compute_org_totals(
    rows: Sequence[RepoCounts],
    unmapped_hf: Mapping[str, HfModelCounts],
) -> tuple[int, int, int, int]:
    """Return ``(pypi, hf, github_releases, total)`` across user-facing MedMLX packages."""
    included = [row for row in rows if row.include_in_org_total]
    pypi = sum(row.pypi_total for row in included)
    hf = sum(row.hf_total for row in included) + sum(
        c.downloads_all_time for c in unmapped_hf.values()
    )
    gh = sum(row.github_releases for row in included)
    return pypi, hf, gh, pypi + hf + gh


def render_markdown_report(
    rows: Sequence[RepoCounts],
    unmapped_hf: Mapping[str, HfModelCounts],
    *,
    updated_utc: str,
) -> str:
    """Render the breakdown README written to the ``badges`` branch."""
    org_pypi, org_hf, org_gh, org_total = compute_org_totals(rows, unmapped_hf)
    user_rows = sorted(
        (r for r in rows if r.include_in_org_total),
        key=lambda r: (-r.total, r.slug),
    )
    core_rows = [r for r in rows if not r.include_in_org_total]

    lines = [
        "# MedMLX Downloads",
        "",
        f"Updated `{updated_utc}`.",
        "",
        (
            f"**Total across MedMLX packages and weights:** `{org_total:,}` "
            f"(PyPI `{org_pypi:,}` · Hugging Face `{org_hf:,}` · GitHub Releases `{org_gh:,}`)."
        ),
        "",
        "| Repository | PyPI | Hugging Face | GitHub Releases | Total |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for row in user_rows:
        if row.github_repo is None:
            repo_link = f"[{row.slug}](https://pypi.org/project/{row.pypi_package}/)"
        else:
            repo_link = f"[{row.slug}](https://github.com/{ORG}/{row.github_repo})"
        lines.append(
            f"| {repo_link} | {row.pypi_total:,} | {row.hf_total:,} "
            f"| {row.github_releases:,} | **{row.total:,}** |"
        )
    if core_rows:
        lines.extend(
            [
                "",
                "## Shared runtime library",
                "",
                (
                    "`medmlx-core` is installed as a dependency of `medmlx` and each model runtime, "
                    "so it is listed separately and excluded from the organization total above."
                ),
                "",
                "| Package | PyPI | Hugging Face | GitHub Releases | Total |",
                "| :--- | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in core_rows:
            pkg_link = f"[{row.slug}](https://pypi.org/project/{row.pypi_package}/)"
            lines.append(
                f"| {pkg_link} | {row.pypi_total:,} | {row.hf_total:,} "
                f"| {row.github_releases:,} | **{row.total:,}** |"
            )
    if unmapped_hf:
        lines.extend(
            [
                "",
                "## Additional Hugging Face repositories",
                "",
                "| Model repository | Hugging Face (all-time) |",
                "| :--- | ---: |",
            ]
        )
        for repo_id, counts in sorted(unmapped_hf.items()):
            lines.append(
                f"| [{repo_id}](https://huggingface.co/{repo_id}) | {counts.downloads_all_time:,} |"
            )
    lines.extend(
        [
            "",
            "## Methodology",
            "",
            (
                "- **PyPI:** cumulative daily counts from `pypistats.org` (`mirrors=false`), "
                "persisted in `history/pypi_daily.json` so days older than 180 days are retained."
            ),
            "- **Hugging Face:** `downloadsAllTime` from the Hugging Face Hub API across public `MedMLX/*` repositories.",
            "- **GitHub Releases:** sum of `download_count` across published release assets.",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(
    out_dir: Path,
    rows: Sequence[RepoCounts],
    history: Mapping[str, Mapping[str, int]],
    unmapped_hf: Mapping[str, HfModelCounts],
    *,
    updated_utc: str,
) -> None:
    """Write Shields.io endpoint JSONs, history, summary.json and README.md."""
    out_dir.mkdir(parents=True, exist_ok=True)
    history_dir = out_dir / "history"
    history_dir.mkdir(parents=True, exist_ok=True)

    org_pypi, org_hf, org_gh, org_total = compute_org_totals(rows, unmapped_hf)

    for row in rows:
        badge_path = out_dir / f"{row.slug}.json"
        badge_path.write_text(
            json.dumps(make_badge_payload(row.total), indent=2) + "\n",
            encoding="utf-8",
        )
        (out_dir / f"{row.slug}.svg").write_text(
            render_badge_svg(row.total),
            encoding="utf-8",
        )
    (out_dir / "medmlx-org.json").write_text(
        json.dumps(make_badge_payload(org_total), indent=2) + "\n",
        encoding="utf-8",
    )
    (out_dir / "medmlx-org.svg").write_text(
        render_badge_svg(org_total),
        encoding="utf-8",
    )

    (history_dir / "pypi_daily.json").write_text(
        json.dumps(history, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    summary = {
        "updated_utc": updated_utc,
        "org_total": {
            "pypi": org_pypi,
            "huggingface": org_hf,
            "github_releases": org_gh,
            "total": org_total,
        },
        "repos": {
            row.slug: {
                "github_repo": row.github_repo,
                "pypi_package": row.pypi_package,
                "hf_repos": list(row.hf_repos),
                "pypi_total": row.pypi_total,
                "pypi_30d": row.pypi_30d,
                "hf_total": row.hf_total,
                "hf_30d": row.hf_30d,
                "github_releases": row.github_releases,
                "total": row.total,
                "include_in_org_total": row.include_in_org_total,
            }
            for row in rows
        },
        "unmapped_hf": {
            repo_id: {
                "downloads_30d": counts.downloads_30d,
                "downloads_all_time": counts.downloads_all_time,
            }
            for repo_id, counts in sorted(unmapped_hf.items())
        },
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out_dir / "README.md").write_text(
        render_markdown_report(rows, unmapped_hf, updated_utc=updated_utc),
        encoding="utf-8",
    )


def print_table(rows: Sequence[RepoCounts], unmapped_hf: Mapping[str, HfModelCounts]) -> None:
    """Print a compact summary table to stdout."""
    org_pypi, org_hf, org_gh, org_total = compute_org_totals(rows, unmapped_hf)
    print(f"{'Repository':24s} {'PyPI':>8s} {'HF':>8s} {'GH':>6s} {'Total':>9s} {'Badge':>8s}")
    print("-" * 68)
    for row in sorted(rows, key=lambda r: (not r.include_in_org_total, -r.total, r.slug)):
        marker = "*" if not row.include_in_org_total else " "
        print(
            f"{row.slug + marker:24s} {row.pypi_total:8,d} {row.hf_total:8,d} "
            f"{row.github_releases:6,d} {row.total:9,d} {format_count(row.total):>8s}"
        )
    print("-" * 68)
    print(
        f"{'ORG TOTAL (excl *)':24s} {org_pypi:8,d} {org_hf:8,d} "
        f"{org_gh:6,d} {org_total:9,d} {format_count(org_total):>8s}"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Write Shields.io JSON badges, history, summary.json and README.md here.",
    )
    parser.add_argument(
        "--history",
        type=Path,
        default=None,
        help="Path to an existing pypi_daily.json to preserve counts older than 180 days.",
    )
    parser.add_argument(
        "--pypi-pause",
        type=float,
        default=0.25,
        help="Seconds to pause between pypistats.org requests (default: 0.25).",
    )
    args = parser.parse_args(argv)

    out_dir = cast(Path | None, args.out_dir)
    history_path = cast(Path | None, args.history)
    if history_path is None and out_dir is not None:
        history_path = out_dir / "history" / "pypi_daily.json"

    existing = load_pypi_history(history_path) if history_path is not None else {}
    github_token = resolve_github_token()
    rows, history, unmapped_hf = collect_all(
        existing_history=existing,
        github_token=github_token,
        pypi_pause_seconds=cast(float, args.pypi_pause),
    )

    if out_dir is not None:
        updated_utc = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
        write_outputs(out_dir, rows, history, unmapped_hf, updated_utc=updated_utc)

    print_table(rows, unmapped_hf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
