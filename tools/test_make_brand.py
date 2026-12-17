"""Regression checks for generated brand SVGs."""

import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cairosvg
from make_brand import OUT, SOCIAL_ARTWORK, font, main, social_card, svg_doc
from textpath import text_path


class SocialPreviewTest(unittest.TestCase):
    def test_repository_previews_share_one_export_directory(self) -> None:
        # MedMLX and .github both select the organization card.
        files = {name: filename for name, filename in SOCIAL_ARTWORK.items() if name != "MedMLX"}
        self.assertEqual({p.name for p in (OUT / "social").glob("*.png")}, set(files.values()) | {"profile.png"})
        with TemporaryDirectory() as work:
            for repo in files:
                with patch("sys.argv", ["make_brand.py", "social", repo, "--out", work]):
                    main()
            self.assertEqual(len({p.name.casefold() for p in Path(work).iterdir()}), len(files))
            for filename in files.values():
                png = (Path(work) / filename).read_bytes()
                self.assertEqual(png, (OUT / "social" / filename).read_bytes())
                self.assertLess(len(png), 1_000_000)

    def test_custom_cards_preserve_original_artwork(self) -> None:
        with TemporaryDirectory() as work, patch("make_brand.OUT", Path(work)):
            folder = Path(work) / "social"
            folder.mkdir()
            original = folder / "MLX-Reason-CT.png"
            original.write_bytes(b"approved")
            social_card("MLX-Reason-CT", "", original)
            self.assertEqual(original.read_bytes(), b"approved")
            for name in ("MLX-Reason-CT", "medmlx-package", "profile", "MERLIN-MLX"):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "--out"):
                    social_card(name, "", folder / f"{name}.png", footer="custom")


class SvgTitleTest(unittest.TestCase):
    def test_title_preserves_xml_metacharacters_and_renders(self) -> None:
        title = "A & B <Research>"
        svg = svg_doc(4, 4, '<rect width="4" height="4"/>', title)
        root = ET.fromstring(svg)
        self.assertEqual(root.findtext("{http://www.w3.org/2000/svg}title"), title)
        png = cairosvg.svg2png(bytestring=svg.encode())
        self.assertIsNotNone(png)
        assert png is not None
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_empty_text_returns_empty_path_without_crashing(self) -> None:
        self.assertEqual(text_path(font("sans"), "", 24), ("", 0.0))


if __name__ == "__main__":
    unittest.main()
