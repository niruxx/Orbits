"""Nerd Fonts catalogue: samples for fonts that are not installed."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from orbits import fonts

RELEASE = {"tag_name": "v3.4.0", "assets": [
    {"name": f"{name}.tar.xz", "size": 1048576, "browser_download_url": f"https://e.org/{name}.tar.xz"} for name in ("Arimo", "Odd", "New")]}
LIST = {"fonts": [{"folderName": "Arimo", "imagePreviewFontSource": "Arimo/Regular/Arimo Regular.ttf"},
                  {"folderName": "Odd", "imagePreviewFontSource": "../../secret.ttf"}]}


class NerdFontsTests(unittest.TestCase):
    def catalogue(self, listing):
        def cached(_name, url, **_options):
            if "api.github.com" in url:
                return RELEASE
            if isinstance(listing, Exception):
                raise listing
            return listing
        with patch.object(fonts, "_cached_json", cached):
            return {item.id: item for item in fonts.NerdFontsSource().catalog()}

    def test_samples_use_the_file_named_for_this_release(self):
        items = self.catalogue(LIST)
        self.assertEqual(items["Arimo"].preview_url, "https://raw.githubusercontent.com/ryanoasis/nerd-fonts/v3.4.0/src/unpatched-fonts/Arimo/Regular/Arimo%20Regular.ttf")
        self.assertEqual((items["Odd"].preview_url, items["New"].preview_url), ("", ""))

    def test_fonts_are_listed_when_the_preview_list_is_unavailable(self):
        with self.assertLogs(fonts.log, "WARNING"):
            items = self.catalogue(OSError("offline"))
        self.assertEqual(len(items), 3)

    def test_the_same_family_from_two_sources_keeps_separate_samples(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(fonts, "PREVIEW_DIR", Path(folder)), \
                patch.object(fonts.net, "get_bytes", side_effect=lambda url, **_: url.encode()), \
                patch("orbits.security.configured_scan"), patch("orbits.security.inspect_archive"):
            google = fonts.preview_font_file(fonts.FontItem("google-fonts", "arimo", "Arimo", preview_url="https://e.org/google.ttf"))
            nerd = fonts.preview_font_file(fonts.FontItem("nerd-fonts", "Arimo", "Arimo", preview_url="https://e.org/nerd.ttf"))
            self.assertEqual((google.read_bytes(), nerd.read_bytes()), (b"https://e.org/google.ttf", b"https://e.org/nerd.ttf"))


if __name__ == "__main__":
    unittest.main()
