"""Regression checks for Direction 1 repository social previews."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image
from social_preview import (
    HEIGHT,
    MAX_BYTES,
    TOP_BAR_HEIGHT,
    WIDTH,
    render_social_preview,
    trim_panel,
    write_social_preview,
    zero_background,
)


class SocialPreviewTest(unittest.TestCase):
    def test_zero_background_and_trim_panel(self) -> None:
        panel = Image.new("RGB", (60, 40), (11, 11, 11))
        for x in range(15, 45):
            for y in range(10, 30):
                panel.putpixel((x, y), (255, 255, 255))

        trimmed = trim_panel(panel, threshold=12, pad=2)
        self.assertEqual(trimmed.size, (34, 24))

        clamped = zero_background(trimmed, floor=12)
        self.assertEqual(clamped.getpixel((0, 0)), (0, 0, 0))
        self.assertEqual(clamped.getpixel((17, 12)), (255, 255, 255))

    def test_render_single_and_two_row_cards_meet_github_contract(self) -> None:
        p1 = Image.new("RGB", (300, 300), (40, 120, 200))
        p2 = Image.new("RGB", (400, 300), (200, 90, 40))
        card = render_social_preview("TotalSegmentator", [p1, p2], gap=32)

        self.assertEqual(card.size, (WIDTH, HEIGHT))
        self.assertEqual(card.getpixel((4, 4)), (0, 0, 0))
        # Crimson "Med" pixels appear inside the left top bar.
        header = card.crop((0, 0, 300, TOP_BAR_HEIGHT))
        crimson = any(
            isinstance(px, tuple) and px[0] > 120 and px[1] < 60 and px[2] < 70
            for px in header.get_flattened_data()
        )
        self.assertTrue(crimson, "Expected crimson MedMLX wordmark in the top-left header")

        # Two-row grid renders and writes under GitHub's 1 MB PNG limit.
        grid = render_social_preview("MLX-Generate-CTMR", [p1, p2, p1, p2], rows=2)
        self.assertEqual(grid.size, (WIDTH, HEIGHT))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "preview.png"
            size = write_social_preview(grid, out)
            self.assertGreater(size, 0)
            self.assertLess(size, MAX_BYTES)
            self.assertTrue(out.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_oversized_preview_never_overwrites_target(self) -> None:
        rng = Image.effect_noise((WIDTH, HEIGHT), 100.0).convert("RGB")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "preview.png"
            out.write_bytes(b"existing")
            with self.assertRaises(ValueError):
                write_social_preview(rng, out)
            self.assertEqual(out.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
