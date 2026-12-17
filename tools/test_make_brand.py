"""Regression checks for generated brand SVGs."""

import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cairosvg
from make_brand import OUT, font, main, svg_doc
from textpath import text_path


class SocialPreviewTest(unittest.TestCase):
    def test_repository_previews_share_one_export_directory(self) -> None:
        files = {
            ".github": "MedMLX.png",
            "medmlx": "medmlx-package.png",
            "medmlx.org": "medmlx.org.png",
            "mlx-segment-ct": "mlx-segment-ct.png",
        }
        with TemporaryDirectory() as work:
            for repo in files:
                with patch("sys.argv", ["make_brand.py", "social", repo, "--out", work]):
                    main()
            self.assertEqual(len({p.name.casefold() for p in Path(work).iterdir()}), len(files))
            for filename in files.values():
                png = (Path(work) / filename).read_bytes()
                self.assertEqual(png, (OUT / "social" / filename).read_bytes())
                self.assertLess(len(png), 1_000_000)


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
