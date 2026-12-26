"""App Colors outside GTK: Plasma schemes and qt6ct are applied and restored independently."""
import configparser
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from orbits import kde, platform_colors as C
from orbits.colors import PRESETS

DARK = PRESETS["Nord"]["dark"]


class PlatformColorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="orbits-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.current, self.accent, self.calls = "BreezeDark", "#112233", []

        def apply_scheme(name, accent=None):
            self.current = name
            if accent:
                self.accent = accent
            self.calls.append(name)

        def apply_accent(value):
            self.accent = value
        for target, name, value in (
                (C, "CONFIG_DIR", self.root / "orbits"), (kde, "data_home", lambda: self.root / "data"),
                (kde, "config_home", lambda: self.root / "config"), (kde, "current_color_scheme", lambda: self.current),
                (kde, "current_accent", lambda: self.accent), (kde, "apply_color_scheme", apply_scheme),
                (kde, "apply_accent", apply_accent), (kde, "color_schemes", lambda: {"BreezeDark": None})):
            context = patch.object(target, name, value)
            context.start()
            self.addCleanup(context.stop)
        (self.root / "orbits").mkdir()

    def desktop(self, name):
        context = patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": name})
        context.start()
        self.addCleanup(context.stop)
        tools = patch.object(C.shutil, "which", lambda tool: "/usr/bin/" + tool)
        tools.start()
        self.addCleanup(tools.stop)

    def test_plasma_scheme_is_applied_then_the_previous_one_restored(self):
        self.desktop("KDE")
        C.apply_plasma(DARK)
        first = self.current
        self.assertRegex(first, r"^Orbits-[0-9a-f]{12}$")
        self.assertEqual(self.accent, "")
        self.assertTrue(C.plasma_applied())
        C.apply_plasma({**DARK, "accent": "#ff0000"})
        self.assertNotEqual(self.current, first)
        self.assertEqual([p.stem for p in (self.root / "data/color-schemes").glob("*.colors")], [self.current])
        C.remove_plasma()
        self.assertEqual((self.current, self.accent), ("BreezeDark", "#112233"))
        self.assertEqual(list((self.root / "data/color-schemes").glob("Orbits-*")), [])

    def test_other_schemes_of_the_user_are_never_touched(self):
        self.desktop("KDE")
        folder = self.root / "data/color-schemes"
        folder.mkdir(parents=True)
        for name in ("Flamenco", "Orbits-mine"):
            (folder / f"{name}.colors").write_text("mine")
        C.apply_plasma(DARK)
        C.remove_plasma()
        self.assertEqual({p.read_text() for p in folder.iterdir()}, {"mine"})
        self.assertEqual(len(list(folder.iterdir())), 2)

    def test_qt6ct_keeps_other_settings_and_restores_the_previous_palette(self):
        self.desktop("Hyprland")
        folder = self.root / "config/qt6ct"
        folder.mkdir(parents=True)
        (folder / "qt6ct.conf").write_text("[Appearance]\nstyle=Fusion\ncolor_scheme_path=/mine.conf\ncustom_palette=false\n[Fonts]\nfixed=x\n")
        C.apply_qt(DARK)
        self.assertTrue(C.qt_applied())
        lines = (folder / "colors/Orbits.conf").read_text().splitlines()
        self.assertTrue(all(len(line.split(",")) == 22 for line in lines[1:]))
        C.remove_qt()
        config = configparser.ConfigParser()
        config.read(folder / "qt6ct.conf")
        self.assertEqual(dict(config["Appearance"]), {"style": "Fusion", "color_scheme_path": "/mine.conf", "custom_palette": "false"})
        self.assertEqual(config["Fonts"]["fixed"], "x")
        self.assertFalse((folder / "colors/Orbits.conf").exists())

    def test_targets_follow_the_desktop(self):
        self.desktop("KDE")
        self.assertTrue(C.plasma_supported())
        self.assertFalse(C.qt_supported())


if __name__ == "__main__":
    unittest.main()
