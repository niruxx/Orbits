"""KWin and Plasma add-ons: consent, package checks, switching and undo. Plasma and KWin are always mocked."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from orbits import kde, plasma_addons as addons, themes, undo
from orbits.asset_validation import validate_package_tree, validate_theme_tree
from orbits.sources.base import Download, Item

CODE_KINDS = [k for k in themes.ADDON_KINDS if k != "plasma-decorations"]


def make_package(folder, kind, identifier="org.example.addon", **metadata):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "metadata.json").write_text(json.dumps(
        {"KPlugin": {"Id": identifier, "Name": "Example"}, "KPackageStructure": addons.STRUCTURES[kind], **metadata}))
    (folder / "contents/splash").mkdir(parents=True)
    (folder / "contents/splash/Splash.qml").write_text("import QtQuick\nItem {}\n")
    (folder / "contents/defaults").write_text("[kdeglobals]\n")
    return folder


class AddonCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config, self.calls, self.loads = {}, [], True

        def write(file, group, key, value):
            self.config.pop((file, key), None) if value is None else self.config.__setitem__((file, key), value)

        def call(_path, _interface, method, arguments=None, reply=None):
            self.calls.append((method, arguments.unpack()[0] if arguments else None))
            return (self.loads,) if reply else ()
        environment = patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.root / "config"), "XDG_DATA_HOME": str(self.root / "data"),
                                              "XDG_CONFIG_DIRS": str(self.root / "etc"), "XDG_DATA_DIRS": str(self.root / "usr")})
        for change in (environment, patch.object(kde, "write", write), patch.object(addons, "_call", call),
                       patch.object(kde, "read", lambda file, _group, key, default="": self.config.get((file, key), default)),
                       patch.object(kde, "_run", side_effect=AssertionError("a real tool was started"))):
            change.start()
            self.addCleanup(change.stop)

    def install_package(self, kind, identifier, **metadata):
        folder = self.root / "data" / kind
        make_package(folder / identifier, kind, identifier, **metadata)
        return [folder]


class PackageTests(AddonCase):
    def test_every_kind_accepts_only_its_own_structure(self):
        for kind in CODE_KINDS:
            package = make_package(self.root / kind, kind)
            for other in CODE_KINDS:
                with self.subTest(package=kind, asked=other):
                    self.assertEqual(addons.is_package(other, package), addons.STRUCTURES[kind] == addons.STRUCTURES[other])

    def test_unsafe_ids_and_broken_metadata_are_refused(self):
        for number, identifier in enumerate(("../escape", "a/b", ".hidden", "-option", "", "x" * 200)):
            package = make_package(self.root / f"p{number}", "kwin-scripts", identifier or "/")
            with self.subTest(identifier):
                self.assertFalse(addons.is_package("kwin-scripts", package))
        package = make_package(self.root / "broken", "kwin-scripts")
        for text in ("", "[]", '{"KPlugin": 3}', "not json", " " * (1024**2 + 1)):
            (package / "metadata.json").write_text(text)
            self.assertIsNone(addons.read_info(package))

    def test_linked_metadata_is_not_followed(self):
        package = make_package(self.root / "linked", "kwin-scripts")
        (package / "metadata.json").rename(self.root / "elsewhere.json")
        (package / "metadata.json").symlink_to(self.root / "elsewhere.json")
        self.assertIsNone(addons.read_info(package))

    def test_control_characters_are_removed_from_names(self):
        package = make_package(self.root / "p", "kwin-scripts", KPlugin={"Id": "good", "Name": "A\u202e\n\x1bB"})
        self.assertEqual(addons.read_info(package).name, "AB")

    def test_scripts_are_allowed_but_compiled_code_and_links_are_not(self):
        package = make_package(self.root / "p", "kwin-scripts")
        (package / "contents/main.js").write_text("workspace;")
        validate_package_tree(package)
        for name, content in (("tool", b"\x7fELF\x02"), ("plugin.so.1", b"text"), ("a.dll", b"MZ\x90")):
            (package / name).write_bytes(content)
            with self.subTest(name), self.assertRaises(ValueError):
                validate_package_tree(package)
            (package / name).unlink()
        (package / "link").symlink_to("/etc/passwd")
        with self.assertRaises(ValueError):
            validate_package_tree(package)

    def test_decoration_settings_are_text_and_only_for_decorations(self):
        theme = self.root / "Nice"
        theme.mkdir()
        (theme / "decoration.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
        (theme / "Nicerc").write_text("[General]\nShadow=true\n")
        validate_theme_tree(theme, "plasma-decorations")
        with self.assertRaises(ValueError):
            validate_theme_tree(theme, "themes")
        for content in (b"\x7fELF", b"#!/bin/sh\n", b"[General]\0"):
            (theme / "Nicerc").write_bytes(content)
            with self.subTest(content), self.assertRaises(ValueError):
                validate_theme_tree(theme, "plasma-decorations")


class ConsentTests(AddonCase):
    def test_every_kind_with_code_is_marked_and_refuses_without_consent(self):
        item, download = Item(source="local", id="x", title="X"), Download("x.zip", "file:///nonexistent.zip")
        for kind in CODE_KINDS:
            with self.subTest(kind):
                self.assertTrue(themes.KINDS[kind].code)
                manager = themes.ThemeManager(themes.KINDS[kind])
                with patch("orbits.net.run_async") as work, self.assertRaisesRegex(RuntimeError, "permission"):
                    manager.install(item, download, self.fail)
                work.assert_not_called()
                self.assertEqual(manager.busy, {})
        self.assertFalse(themes.KINDS["plasma-decorations"].code)

    def test_plasma_5_packages_are_explained(self):
        archive = self.root / "old.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("old/metadata.desktop", "[Desktop Entry]\nName=Old\n")
            bundle.writestr("old/contents/code/main.js", "")
        unpacked = self.root / "unpacked"
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(unpacked)
        self.assertEqual(themes.find_themes(unpacked, themes.KINDS["kwin-scripts"]), [])
        self.assertTrue(addons.outdated(unpacked))


class SwitchTests(AddonCase):
    def test_exclusive_effects_replace_each_other(self):
        for name in ("one", "two"):
            folders = self.install_package("kwin-effects", name, **{"org.kde.kwin.effect": {"exclusiveGroup": "minimize"}})
        self.assertEqual(addons.set_enabled("kwin-effects", "one", True, folders), [])
        self.assertEqual(addons.set_enabled("kwin-effects", "two", True, folders), ["one"])
        self.assertEqual(addons.enabled("kwin-effects", folders), {"two"})

    def test_effect_that_does_not_load_restores_the_replaced_one(self):
        for name in ("one", "two"):
            folders = self.install_package("kwin-effects", name, **{"org.kde.kwin.effect": {"exclusiveGroup": "minimize"}})
        addons.set_enabled("kwin-effects", "one", True, folders)
        self.loads = False
        with self.assertRaisesRegex(RuntimeError, "could not load"):
            addons.set_enabled("kwin-effects", "two", True, folders)
        self.assertEqual(addons.enabled("kwin-effects", folders), {"one"})

    def test_turning_a_script_off_unloads_it(self):
        folders = self.install_package("kwin-scripts", "tiling")
        addons.set_enabled("kwin-scripts", "tiling", True, folders)
        self.calls.clear()
        addons.set_enabled("kwin-scripts", "tiling", False, folders)
        self.assertIn(("unloadScript", "tiling"), self.calls)
        self.assertEqual(addons.enabled("kwin-scripts", folders), set())

    def test_unknown_addons_change_nothing(self):
        with self.assertRaises(RuntimeError):
            addons.set_enabled("kwin-scripts", "missing", True, [self.root])
        for kind in ("plasma-decorations", "kwin-switchers", "plasma-splash", "plasma-global", "plasma-wallpapers"):
            with self.subTest(kind), self.assertRaises(RuntimeError):
                addons.apply(kind, "missing", [self.root])
        self.assertEqual((self.config, self.calls), ({}, []))


class ChoiceTests(AddonCase):
    def test_choices_are_written_and_undo_restores_them(self):
        before = addons.snapshot()
        addons.apply("kwin-switchers", "sw", self.install_package("kwin-switchers", "sw"))
        addons.apply("plasma-splash", "sp", self.install_package("plasma-splash", "sp"))
        decoration = self.root / "aurorae/Nice"
        decoration.mkdir(parents=True)
        (decoration / "decoration.svg").write_text("<svg/>")
        addons.apply("plasma-decorations", "Nice", [decoration.parent])
        self.assertEqual((addons.current_switcher(), addons.current_splash(), addons.current_decoration()), ("sw", "sp", "Nice"))
        addons.restore(before)
        self.assertEqual(addons.snapshot(), before)

    def test_widget_undo_removes_exactly_that_widget(self):
        folders = self.install_package("plasma-widgets", "clock")
        with patch.object(kde, "_script", return_value="7 42") as script, patch.object(undo, "publish") as publish:
            addons.add_widget("clock", True, folders)
            self.assertIn('addWidget("clock")', script.call_args.args[0])
            publish.call_args.args[1]()
            self.assertIn("panelById(7).widgetById(42)", script.call_args.args[0])
        with patch.object(kde, "_script", return_value=""), patch.object(undo, "publish") as publish:
            with self.assertRaises(RuntimeError):
                addons.add_widget("clock", False, folders)
            publish.assert_not_called()


if __name__ == "__main__":
    unittest.main()
