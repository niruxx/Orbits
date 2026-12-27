"""Plasma adapter: parsing, conversions and untrusted color schemes. Plasma's tools are always mocked."""
import gzip
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from orbits import kde, palettes
from orbits.asset_validation import expand_svgz, validate_theme_tree
from orbits.colors import PRESETS


class ConfigTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "config/kdedefaults").mkdir(parents=True)
        (self.root / "data/color-schemes").mkdir(parents=True)
        environment = patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.root / "config"),
                                              "XDG_DATA_HOME": str(self.root / "data"),
                                              "XDG_CONFIG_DIRS": str(self.root / "etc"),
                                              "XDG_DATA_DIRS": str(self.root / "usr"),
                                              "XDG_CURRENT_DESKTOP": "KDE"})
        environment.start()
        self.addCleanup(environment.stop)
        run = patch.object(kde, "_run", return_value="")
        self.run = run.start()
        self.addCleanup(run.stop)

    def config(self, name, text):
        (self.root / "config" / name).write_text(text)

    def test_user_values_win_over_global_theme_defaults(self):
        self.config("kdedefaults/kdeglobals", "[General]\nColorScheme=BreezeDark\n[Icons]\nTheme=breeze-dark\n")
        self.assertEqual(kde.current_color_scheme(), "BreezeDark")
        self.config("kdeglobals", "[General]\nColorScheme=Flamenco\nAccentColor=61,174,233\n")
        self.assertEqual(kde.current_color_scheme(), "Flamenco")
        self.assertEqual(kde.current_accent(), "#3daee9")
        self.assertEqual(kde.KdeInterface().get_string("icon-theme"), "breeze-dark")

    def test_nested_groups_and_wallpaper(self):
        image = self.root / "a b.png"
        image.write_bytes(b"x")
        self.config("plasma-org.kde.plasma.desktop-appletsrc",
                    f"[Containments][1][Wallpaper][org.kde.image][General]\nImage={image.as_uri()}\n")
        self.assertEqual(kde.current_wallpaper(), image)
        self.config("kscreenlockerrc", f"[Greeter][Wallpaper][org.kde.image][General]\nImage={image}\n")
        self.assertEqual(kde.lock_wallpaper(), image)

    def test_fonts_round_trip(self):
        for pango in ("Noto Sans 10", "Inter Semi-Bold 11", "Hack Bold Italic 9.5"):
            self.assertEqual(kde.font_to_pango(kde.font_from_pango(pango)), pango)
        self.assertEqual(kde.font_to_pango("Noto Sans,10,-1,5,75,0,0,0,0,0"), "Noto Sans Bold 10")
        self.assertTrue(kde.font_from_pango("Inter 11 @wght=650").startswith("Inter,11,"))
        with self.assertRaises(ValueError):
            kde.font_from_pango("Evil,Font 10")

    def test_values_cannot_become_options(self):
        kde.write("kscreenlockerrc", kde.LOCK_IMAGE, "Image", "--delete")
        argv = self.run.call_args.args[0]
        self.assertEqual(argv[argv.index("--") + 1:], ["--delete"])
        self.assertEqual(argv.count("--group"), 4)

    def test_scheme_import_keeps_only_color_data(self):
        source = self.root / "scheme.colors"
        source.write_text("[General]\nName=Nice\nExec=rm\n[Colors:Window]\nBackgroundNormal=1,2,3\n"
                          "ForegroundNormal=4,5,6\nEvil=1,1,1\nDecorationFocus=300,1,1\n[Other]\nx=y\n")
        scheme = kde.read_scheme(source)
        self.assertEqual(scheme["colors"], {"Window": {"BackgroundNormal": (1, 2, 3), "ForegroundNormal": (4, 5, 6)}})
        text = kde.scheme_text(scheme, "Nice")
        self.assertNotIn("Exec", text)
        source.write_text(text)
        self.assertEqual(kde.read_scheme(source), scheme)
        source.write_text("not a scheme")
        with self.assertRaises(ValueError):
            kde.read_scheme(source)

    def test_every_preset_makes_a_valid_scheme(self):
        for name, palette in PRESETS.items():
            for tone, variant in palette.items():
                if variant:
                    path = self.root / f"data/color-schemes/{tone}.colors"
                    path.write_text(kde.scheme_text(kde.palette_scheme(variant, name), tone))
                    self.assertEqual(kde.scheme_swatches(path)[0], palettes.hex_color(palettes.rgb(variant["window_bg"])))

    def test_missing_or_current_schemes_do_not_run_tools(self):
        with self.assertRaises(RuntimeError):
            kde.apply_color_scheme("../../evil")
        self.run.assert_not_called()

    def test_undo_restores_only_changed_values(self):
        self.config("kdeglobals", "[General]\nColorScheme=A\n[Icons]\nTheme=one\n")
        with patch.object(kde, "wallpapers", side_effect=RuntimeError("no shell")):
            state = kde.State()
        with patch.object(kde, "icon_tool", return_value=None):
            state.restore()
            self.run.assert_not_called()
            self.config("kdeglobals", "[General]\nColorScheme=A\n[Icons]\nTheme=two\n")
            state.restore()
        self.assertEqual(self.run.call_count, 1)
        self.assertEqual(self.run.call_args.args[0][-1], "one")

    def test_user_cursor_themes_are_visible_to_plasma(self):
        theme = self.root / "data/icons/Mine"
        (theme / "cursors").mkdir(parents=True)
        link = self.root / "home/.icons/Mine"
        (self.root / "home").mkdir()
        with patch.object(kde.Path, "home", return_value=self.root / "home"):
            kde.apply_cursor("Mine")
            self.assertEqual(link.resolve(), theme.resolve())
            kde.apply_cursor("Mine")  # already linked
            kde.apply_cursor("breeze_cursors")  # a system theme needs no link
            self.assertEqual([p.name for p in link.parent.iterdir()], ["Mine"])
            kde.forget_cursor("Mine")
            self.assertFalse(link.is_symlink())
            link.mkdir()  # the user's own folder is never replaced or removed
            kde.apply_cursor("Mine")
            kde.forget_cursor("Mine")
            self.assertTrue(link.is_dir() and not link.is_symlink())

    def test_removed_themes_fall_back_to_plasmas_own(self):
        from orbits import themes
        self.assertEqual([themes.fallback(k) for k in ("gtk", "icons", "cursors")], ["Breeze", "breeze", "breeze_cursors"])
        with patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "GNOME"}):
            self.assertEqual(themes.fallback("cursors"), "Adwaita")

    def test_spanning_is_refused(self):
        with self.assertRaises(ValueError):
            kde.set_wallpaper("/tmp/x.png", "spanned")


class PlasmaThemeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "widgets").mkdir()
        (self.root / "metadata.json").write_text("{}")
        (self.root / "colors").write_text("[Colors:Window]\n")

    def test_compressed_artwork_is_expanded_then_validated(self):
        (self.root / "widgets/panel.svgz").write_bytes(gzip.compress(b"<svg xmlns='http://www.w3.org/2000/svg'/>"))
        expand_svgz(self.root)
        validate_theme_tree(self.root, "plasma-themes")
        self.assertTrue((self.root / "widgets/panel.svg").is_file())
        self.assertFalse((self.root / "widgets/panel.svgz").exists())
        (self.root / "widgets/bad.svgz").write_bytes(gzip.compress(b"<svg><script/></svg>"))
        expand_svgz(self.root)
        with self.assertRaises(ValueError):
            validate_theme_tree(self.root, "plasma-themes")

    def test_decompression_bomb_and_code_are_rejected(self):
        bomb = self.root / "widgets/bomb.svgz"
        bomb.write_bytes(gzip.compress(b"0" * (9 * 1024**2)))
        with self.assertRaises(ValueError):
            expand_svgz(self.root)
        bomb.unlink()
        (self.root / "main.qml").write_text("import QtQuick")
        with self.assertRaises(ValueError):
            validate_theme_tree(self.root, "plasma-themes")


if __name__ == "__main__":
    unittest.main()
