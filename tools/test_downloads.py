"""Tests for ``tools/downloads.py``."""

from __future__ import annotations

import json
import tempfile
import unittest
import urllib.error
from collections.abc import Mapping
from datetime import date
from email.message import Message
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import downloads


class DownloadsTests(unittest.TestCase):
    def test_format_count(self) -> None:
        self.assertEqual(downloads.format_count(0), "0")
        self.assertEqual(downloads.format_count(999), "999")
        self.assertEqual(downloads.format_count(1_000), "1k")
        self.assertEqual(downloads.format_count(1_863), "1.9k")
        self.assertEqual(downloads.format_count(32_450), "32.5k")
        self.assertEqual(downloads.format_count(999_999), "1M")
        self.assertEqual(downloads.format_count(1_250_000), "1.2M")

    def test_merge_pypi_history_preserves_older_dates_and_takes_max(self) -> None:
        existing = {
            "medmlx": {"2026-01-01": 50, "2026-12-05": 100, "2026-12-06": 80},
        }
        fresh = {
            "medmlx": {"2026-12-05": 95, "2026-12-06": 90, "2026-12-07": 40},
        }
        merged = downloads.merge_pypi_history(existing, fresh)
        self.assertEqual(
            merged["medmlx"],
            {
                "2026-01-01": 50,
                "2026-12-05": 100,
                "2026-12-06": 90,
                "2026-12-07": 40,
            },
        )

    def test_recent_counts_use_calendar_days(self) -> None:
        daily = {"2026-10-01": 70, "2026-11-07": 40, "2026-11-08": 8,
                 "2026-12-07": 2, "2026-12-08": 19}
        self.assertEqual(downloads.sum_recent_days(daily, through=date(2026, 12, 7)), 10)

    def test_first_release_counts_other_sources_until_pypi_stats_lists_it(self) -> None:
        spec = downloads.RepoSpec("example", "example", "example", ())
        project = {"info": {"name": "example"}, "urls": [{"filename": "example.whl"}]}

        def get(url: str, headers: Mapping[str, str] | None) -> object:
            if "pypistats.org" in url:
                raise urllib.error.HTTPError(url, 404, "Not Found", Message(), None)
            if url == "https://pypi.org/pypi/example/json":
                return project
            if "api.github.com" in url:
                return [{"tag_name": "v0.1.0", "assets": [{"download_count": 3}]}]
            return []

        rows, history, _ = downloads.collect_all(specs=[spec], get_json=get)
        self.assertEqual(rows[0].total, 3)
        self.assertEqual(history, {})
        project.clear()
        with self.assertRaises(urllib.error.HTTPError):
            downloads.collect_all(specs=[spec], get_json=get)

    def test_package_without_public_github_counts_pypi_and_weights(self) -> None:
        spec = downloads.RepoSpec("model", None, "model-mlx", ("MedMLX/weights",))

        def get(url: str, _headers: Mapping[str, str] | None) -> object:
            if "huggingface.co/api/models" in url:
                return [{"id": "MedMLX/weights", "downloadsAllTime": 57}]
            if "pypistats.org/api/packages/model-mlx/overall" in url:
                return {"data": [{"category": "without_mirrors", "date": "2026-12-06", "downloads": 154}]}
            raise AssertionError(f"unexpected URL: {url}")

        rows, _, unmapped = downloads.collect_all(specs=[spec], get_json=get)
        self.assertEqual(downloads.compute_org_totals(rows, unmapped), (154, 57, 0, 211))
        report = downloads.render_markdown_report(rows, unmapped, updated_utc="2026-12-07 17:00 UTC")
        self.assertIn("[model](https://pypi.org/project/model-mlx/)", report)

    def test_collect_all_overlaps_services_and_preserves_pypi_pacing(self) -> None:
        specs = (
            downloads.RepoSpec("medmlx", "medmlx", "medmlx", ()),
            downloads.RepoSpec("medmlx-core", "medmlx", "medmlx-core", ()),
        )
        first_requests = Barrier(2, timeout=5)
        releases: list[str] = []
        pauses: list[float] = []

        def get(url: str, headers: Mapping[str, str] | None) -> object:
            if "api.github.com" in url:
                releases.append(url)
                first_requests.wait()
                return []
            if "pypistats.org" in url:
                if "/medmlx/" in url:
                    first_requests.wait()
                return {"data": []}
            return []

        downloads.collect_all(specs=specs, get_json=get, sleep=pauses.append)
        self.assertEqual(len(releases), 1)
        self.assertEqual(pauses, [0.25])

    def test_collect_all_splits_medmlx_core_and_computes_org_totals(self) -> None:
        specs = (
            downloads.RepoSpec("medmlx", "medmlx", "medmlx", (), release_filter="exclude_core"),
            downloads.RepoSpec(
                "medmlx-core",
                "medmlx",
                "medmlx-core",
                (),
                release_filter="core_only",
                include_in_org_total=False,
            ),
            downloads.RepoSpec(
                "nnunet-mlx",
                "nnunet-mlx",
                "nnunet-mlx",
                ("MedMLX/nnunet-liver-mlx", "MedMLX/siam"),
            ),
        )

        def fake_get(url: str, _headers: Mapping[str, str] | None) -> object:
            if "huggingface.co/api/models" in url:
                return [
                    {"id": "MedMLX/nnunet-liver-mlx", "downloads": 10, "downloadsAllTime": 25},
                    {"id": "MedMLX/siam", "downloads": 5, "downloadsAllTime": 15},
                    {"id": "MedMLX/new-model", "downloads": 2, "downloadsAllTime": 7},
                ]
            if "repos/MedMLX/medmlx/releases" in url:
                return [
                    {"tag_name": "v0.13.0", "assets": [{"download_count": 12}]},
                    {"tag_name": "core-v0.3.4", "assets": [{"download_count": 30}]},
                ]
            if "repos/MedMLX/nnunet-mlx/releases" in url:
                return [{"tag_name": "v0.7.0", "assets": [{"download_count": 4}]}]
            if "pypistats.org/api/packages/medmlx/overall" in url:
                return {"data": [{"category": "without_mirrors", "date": "2026-12-06", "downloads": 200}]}
            if "pypistats.org/api/packages/medmlx-core/overall" in url:
                return {"data": [{"category": "without_mirrors", "date": "2026-12-06", "downloads": 500}]}
            if "pypistats.org/api/packages/nnunet-mlx/overall" in url:
                return {"data": [{"category": "without_mirrors", "date": "2026-12-06", "downloads": 150}]}
            raise AssertionError(f"unexpected URL: {url}")

        rows, history, unmapped = downloads.collect_all(
            specs=specs,
            get_json=fake_get,
            pypi_pause_seconds=0.0,
        )
        by_slug = {r.slug: r for r in rows}
        self.assertEqual(by_slug["medmlx"].github_releases, 12)
        self.assertEqual(by_slug["medmlx"].total, 212)
        self.assertEqual(by_slug["medmlx-core"].github_releases, 30)
        self.assertEqual(by_slug["medmlx-core"].total, 530)
        self.assertEqual(by_slug["nnunet-mlx"].hf_total, 40)
        self.assertEqual(by_slug["nnunet-mlx"].total, 194)
        self.assertEqual(list(unmapped), ["MedMLX/new-model"])

        org_pypi, org_hf, org_gh, org_total = downloads.compute_org_totals(rows, unmapped)
        self.assertEqual((org_pypi, org_hf, org_gh, org_total), (350, 47, 16, 413))

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            downloads.write_outputs(
                out_dir, rows, history, unmapped, updated_utc="2026-12-07 17:00 UTC",
            )
            org_badge = json.loads((out_dir / "medmlx-org.json").read_text(encoding="utf-8"))
            self.assertEqual(org_badge["schemaVersion"], 1)
            self.assertEqual(org_badge["label"], "Downloads")
            self.assertEqual(org_badge["message"], "413")
            org_svg = (out_dir / "medmlx-org.svg").read_text(encoding="utf-8")
            self.assertIn('height="20"', org_svg)
            self.assertIn("Downloads: 413", org_svg)
            self.assertIn(">413<", org_svg)
            self.assertTrue((out_dir / "history" / "pypi_daily.json").is_file())
            readme = (out_dir / "README.md").read_text(encoding="utf-8")
            self.assertIn("MedMLX/new-model", readme)
            self.assertIn("medmlx-core", readme)

    def test_unexpected_api_shapes_fail_instead_of_publishing_zero(self) -> None:
        spec = downloads.RepoSpec("example", "example", "example", ())

        def bad_hf(url: str, _headers: Mapping[str, str] | None) -> object:
            return {"error": "upstream failure"}

        with self.assertRaises(TypeError):
            downloads.fetch_hf_counts(bad_hf)

        def bad_gh(url: str, _headers: Mapping[str, str] | None) -> object:
            return {"message": "rate limit exceeded"}

        with self.assertRaises(TypeError):
            downloads.fetch_github_release_downloads("example", bad_gh)

        def bad_pypi(url: str, _headers: Mapping[str, str] | None) -> object:
            if "huggingface.co" in url or "api.github.com" in url:
                return []
            return {"data": "corrupt"}

        with self.assertRaises(TypeError):
            downloads.collect_all(
                specs=[spec],
                existing_history={"example": {"2026-12-06": 10}},
                get_json=bad_pypi,
            )

    def test_missing_gh_binary_falls_back_to_empty_token(self) -> None:
        with (
            patch.dict("os.environ", {"GITHUB_TOKEN": ""}),
            patch("downloads.subprocess.run", side_effect=FileNotFoundError),
        ):
            self.assertEqual(downloads.resolve_github_token(), "")


if __name__ == "__main__":
    unittest.main()
