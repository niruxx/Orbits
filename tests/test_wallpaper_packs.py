"""Wallpaper downloads that contain more than plain images."""
from pathlib import Path
import shutil
import tarfile
import tempfile
import types
import unittest
from unittest.mock import patch

from orbits import library


def decode(source, destination, **_options):
    """Stand-in for the isolated decoder: rejects files that say so."""
    if b"broken" in Path(source).read_bytes():
        raise RuntimeError("Protected image processing failed")
    destination = Path(destination)
    destination.mkdir(parents=True)
    return [Path(shutil.copy(source, destination / "frame-000.png"))]


class PackTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="orbits-test-pack-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def install(self, files, name="pack.tar.xz", content_type="application/x-xz"):
        source = self.root / "source"
        source.mkdir()
        for file, content in files.items():
            (source / file).write_bytes(content)

        def download(_url, target, *_args, **_kwargs):
            if name.endswith(".tar.xz"):
                with tarfile.open(target, "w:xz") as archive:
                    archive.add(source, "Pack")
            else:
                shutil.copy(source / name, target)
            return content_type, None

        def extract(archive, destination, wanted):
            with tarfile.open(archive) as bundle:
                bundle.extractall(destination, [m for m in bundle if m.isdir() or wanted(m.name)], filter="data")
        item = types.SimpleNamespace(source="kde", id="1", key="kde:1", title="Pack", author="", page_url="", thumb_url="", updated="")
        with patch.object(library, "download_dir", return_value=self.root / "wallpapers"), patch.object(library.net, "download", download), \
                patch("orbits.safe_archive.extract", extract), patch("orbits.image_safety.normalize_images", decode):
            entry = library.Library._download_blocking(None, item, types.SimpleNamespace(name=name, url="https://e.org/a"), None)
        for record in entry["files"]:
            self.assertTrue(Path(record["light"]).is_file())
        return [record["name"] for record in entry["files"]]

    def test_vector_source_beside_the_wallpapers_is_ignored(self):
        self.assertEqual(self.install({"Sweet-S1.png": b"1", "Sweet-space.png": b"2", "source.svg": b"<svg/>"}), ["Sweet-S1", "Sweet-space"])

    def test_one_unreadable_image_does_not_block_the_pack(self):
        self.assertEqual(self.install({"a.png": b"broken", "b.png": b"2", "c-dark.png": b"broken", "c-light.png": b"3",
                                       "d-dark.png": b"4", "d-light.png": b"broken"}), ["b", "c-light", "d-light"])

    def test_nothing_is_installed_when_no_image_can_be_read(self):
        with self.assertRaisesRegex(RuntimeError, "Protected image"):
            self.install({"a.png": b"broken"})
        self.assertEqual(list((self.root / "wallpapers").iterdir()), [])

    def test_vector_only_download_says_why(self):
        with self.assertRaisesRegex(RuntimeError, "SVG"):
            self.install({"wall.svg": b"<svg/>"}, "wall.svg", "image/svg+xml")


if __name__ == "__main__":
    unittest.main()
