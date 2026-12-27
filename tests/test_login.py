"""SDDM and Plasma Login Manager backends, run against temporary directories (no root needed)."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from orbits.gdm import helper as H
from orbits.login import common, plasma, sddm

JPEG = b"\xff\xd8\xff" + b"pixels" + b"\xff\xd9"


class LoginHelperTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="orbits-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "themes/breeze").mkdir(parents=True)
        (self.root / "themes/breeze/metadata.desktop").write_text("[SddmGreeterTheme]\nName=Breeze\n")
        (self.root / "themes/breeze/theme.conf").write_text("[General]\nbackground=x.png\ntype=image\nshowClock=true\n")
        self.greeter = {name: None for name in H.GREETER_FILES}
        for name, value in {"SDDM_CONF": "sddm.conf", "SDDM_DROPIN": "sddm.conf.d/zz-orbits.conf", "SDDM_THEMES": "themes",
                            "PLASMALOGIN_CONF": "plasmalogin.conf", "LOGIN_STATE": "state", "DATA_DIR": "share",
                            "UNDO_DIR": "undo"}.items():
            context = patch.object(H, name, str(self.root / value))
            context.start()
            self.addCleanup(context.stop)
        for name, function in {"read_greeter": lambda: dict(self.greeter), "write_greeter": self.greeter.update}.items():
            context = patch.object(H, name, function)
            context.start()
            self.addCleanup(context.stop)

    def spec(self, **spec):
        path = self.root / "spec.json"
        path.write_text(json.dumps(spec))
        return str(path)

    def image(self, data=JPEG):
        path = self.root / "background.jpg"
        path.write_bytes(data)
        return str(path)

    def test_plasma_apply_then_reset_restores_the_original_exactly(self):
        conf = self.root / "plasmalogin.conf"
        original = "# mine\n[Greeter]\nShowClock=false\nOther=kept\n\n[X11]\nServerPath=/usr/bin/X\n"
        conf.write_text(original)
        spec = self.spec(config={"Greeter": {"ShowClock": "true"}, "Autologin": {"User": None}}, background=self.image(),
                         greeter={"kdeglobals": "[Icons]\nTheme=breeze\n"})
        H.cmd_login_apply("plasmalogin", spec)
        text = conf.read_text()
        self.assertIn("ShowClock=true\nOther=kept", text)
        self.assertIn("[Greeter][Wallpaper][org.kde.image][General]\nImage=file://" + str(self.root / "share"), text)
        self.assertEqual(self.greeter["kdeglobals"], "[Icons]\nTheme=breeze\n")
        H.cmd_login_apply("plasmalogin", spec)  # applying twice must not forget the original
        H.cmd_login_reset("plasmalogin")
        restored = H.merge_ini(conf.read_text(), {"Greeter": {"ShowClock": None}})[1]
        self.assertEqual(restored["Greeter"]["ShowClock"], "false")
        self.assertNotIn("Image=", conf.read_text())
        self.assertIn("# mine", conf.read_text())
        self.assertIsNone(self.greeter["kdeglobals"])
        self.assertFalse((self.root / "share").exists())

    def test_untouched_file_is_restored_byte_for_byte(self):
        conf = self.root / "plasmalogin.conf"
        for original in ("# mine\n[Greeter]\nShowClock=true\n\n[Autologin]\nSession=plasma\n", "[Autologin]\nSession=x\nUser=kim", "", "\n\n"):
            with self.subTest(original):
                conf.write_text(original)
                spec = self.spec(config={"Greeter": {"ShowClock": "false"}, "Autologin": {"Session": None, "User": None}}, background=self.image())
                H.cmd_login_apply("plasmalogin", spec)
                H.cmd_login_apply("plasmalogin", spec)
                H.cmd_login_reset("plasmalogin")
                self.assertEqual(conf.read_text(), original)

    def test_reset_of_an_edited_file_leaves_no_empty_groups(self):
        conf = self.root / "plasmalogin.conf"
        conf.write_text("[Greeter]\nShowClock=true\n\n[Empty]\n")
        H.cmd_login_apply("plasmalogin", self.spec(config={"Greeter": {"ShowClock": "false"}}, background=self.image()))
        conf.write_text(conf.read_text() + "[Site]\nKey=1\n")
        H.cmd_login_reset("plasmalogin")
        self.assertEqual(conf.read_text(), "[Greeter]\nShowClock=true\n\n[Empty]\n[Site]\nKey=1\n")

    def test_reset_keeps_later_administrator_changes_and_removes_created_files(self):
        conf = self.root / "plasmalogin.conf"
        H.cmd_login_apply("plasmalogin", self.spec(config={"Greeter": {"ShowClock": "false", "PreselectedUser": "kim"}}))
        conf.write_text(conf.read_text().replace("PreselectedUser=kim", "PreselectedUser=lee"))
        H.cmd_login_reset("plasmalogin")
        self.assertIn("PreselectedUser=lee", conf.read_text())
        self.assertNotIn("ShowClock", conf.read_text())
        conf.unlink()
        H.cmd_login_apply("plasmalogin", self.spec(config={"Greeter": {"ShowClock": "false"}}))
        H.cmd_login_reset("plasmalogin")
        self.assertFalse(conf.exists())

    def test_sddm_updates_conflicting_main_file_and_theme_options(self):
        (self.root / "sddm.conf").write_text("[Theme]\nCurrent=maya\n[X11]\nServerPath=/x\n")
        H.cmd_login_apply("sddm", self.spec(config={"Theme": {"Current": "breeze", "Font": "Inter,10,-1,5,400,0"}},
                                            theme_options={"showClock": "false"}, background=self.image(),
                                            background_option="background"))
        self.assertEqual((self.root / "sddm.conf").read_text(), "[Theme]\nCurrent=breeze\n[X11]\nServerPath=/x\n")
        self.assertIn("Font=Inter,10", (self.root / "sddm.conf.d/zz-orbits.conf").read_text())
        user = (self.root / "themes/breeze/theme.conf.user").read_text()
        self.assertIn("showClock=false", user)
        self.assertIn("background=" + str(self.root / "share/login-sddm-"), user)
        H.cmd_login_reset("sddm")
        self.assertEqual((self.root / "sddm.conf").read_text(), "[Theme]\nCurrent=maya\n[X11]\nServerPath=/x\n")
        self.assertFalse((self.root / "sddm.conf.d/zz-orbits.conf").exists())
        self.assertFalse((self.root / "themes/breeze/theme.conf.user").exists())

    def test_rejected_specs_write_nothing(self):
        bad = [
            ("sddm", dict(config={"X11": {"ServerPath": "/tmp/evil"}})),
            ("sddm", dict(config={"General": {"HaltCommand": "/tmp/evil"}})),
            ("sddm", dict(config={"Theme": {"Current": "../../tmp"}})),
            ("sddm", dict(config={"Theme": {"Current": "missing"}})),
            ("sddm", dict(config={"Autologin": {"User": "a\n[X11]"}})),
            ("sddm", dict(config={"Theme": {"Current": "breeze"}}, theme_options={"unknown": "1"})),
            ("sddm", dict(config={"Theme": {"Current": "breeze"}}, theme_options={"type": "a\nb"})),
            ("sddm", dict(config={"Theme": {"Current": "breeze"}}, theme_options={"type": "@Variant(x)"})),
            ("plasmalogin", dict(config={"Greeter": {"WallpaperPluginId": "com.evil"}})),
            ("plasmalogin", dict(config={}, greeter={"../x": ""})),
            ("plasmalogin", dict(config={}, greeter={"kdeglobals": "[a]\nExec[$e]=$(id)\n"})),
            ("plasmalogin", dict(config={}, background=self.image(b"not a jpeg"))),
            ("other", dict(config={})),
        ]
        for dm, spec in bad:
            with self.subTest(dm=dm, spec=spec), self.assertRaises((ValueError, PermissionError)):
                H.cmd_login_apply(dm, self.spec(**spec))
        for name in ("sddm.conf.d", "plasmalogin.conf", "themes/breeze/theme.conf.user", "state"):
            self.assertFalse((self.root / name).exists(), name)

    def test_locked_and_linked_files_are_refused(self):
        conf = self.root / "plasmalogin.conf"
        conf.write_text("[Greeter]\nShowClock[$i]=false\n")
        with self.assertRaises(PermissionError):
            H.cmd_login_apply("plasmalogin", self.spec(config={"Greeter": {"ShowClock": "true"}}))
        conf.unlink()
        (self.root / "target").write_text("")
        conf.symlink_to(self.root / "target")
        with self.assertRaises(ValueError):
            H.cmd_login_apply("plasmalogin", self.spec(config={"Greeter": {"ShowClock": "true"}}))

    def test_undo_restores_files_and_greeter(self):
        conf = self.root / "plasmalogin.conf"
        conf.write_text("[Greeter]\nShowClock=false\n")
        self.greeter["kdeglobals"] = "old"
        spec = self.spec(config={"Greeter": {"ShowClock": "true"}}, greeter={"kdeglobals": "[Icons]\nTheme=a\n"})
        token = H.capture_undo(["helper", "login-apply", "plasmalogin", spec])
        H.cmd_login_apply("plasmalogin", spec)
        H.cmd_undo(token)
        self.assertEqual(conf.read_text(), "[Greeter]\nShowClock=false\n")
        self.assertEqual(self.greeter["kdeglobals"], "old")
        self.assertFalse((self.root / "state").exists() and list((self.root / "state").iterdir()))


class BackendTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="orbits-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for target, name, value in ((common, "CONFIG_DIR", self.root), (common, "EXPORT_DIR", self.root / "export"),
                                    (sddm, "THEMES", self.root / "themes"), (sddm, "CONF", self.root / "sddm.conf"),
                                    (sddm, "CONF_DIR", self.root / "none"), (sddm, "SYSTEM_DIR", self.root / "none"),
                                    (plasma, "CONF", self.root / "plasmalogin.conf"), (plasma, "SOURCES", []),
                                    (plasma, "SOURCE_DIRS", []), (plasma, "GREETERS", ())):
            context = patch.object(target, name, value)
            context.start()
            self.addCleanup(context.stop)

    def theme(self, name, options):
        directory = self.root / "themes" / name
        directory.mkdir(parents=True)
        (directory / "metadata.desktop").write_text(f"[SddmGreeterTheme]\nName={name}\nQtVersion=6\n")
        (directory / "theme.conf").write_text("[General]\n" + options)

    def keys(self, backend):
        return {r["key"] for tab in backend.tabs() for s in tab["sections"] for r in s["rows"]}

    def test_each_sddm_theme_offers_only_its_own_options(self):
        self.theme("one", "background=a.png\nshowClock=true\ntype=image\n")
        self.theme("two", "accentShade=\n")
        (self.root / "sddm.conf").write_text("[Theme]\nCurrent=one\n")
        backend = sddm.SddmLogin()
        self.assertLessEqual({"bg_mode", "option:showClock"}, self.keys(backend))
        backend.set("theme", "two")
        self.assertNotIn("bg_mode", self.keys(backend))
        self.assertIn("option:accentShade", self.keys(backend))

    def test_specs_pass_the_helper_allow_list(self):
        self.theme("one", "background=a.png\nshowClock=true\ntype=image\n")
        backend = sddm.SddmLogin()
        backend.set("option:showClock", "false")
        spec = backend.build_spec("/x.jpg")
        H._validate_login_config("sddm", spec["config"])
        self.assertEqual(spec["theme_options"], {"showClock": "false", "type": "image"})
        login = plasma.PlasmaLogin()
        login.set("sync_appearance", True)
        login.set("accent", "#c3b0f5")
        login.set("font", "Inter 11")
        login.set("cursor_theme", "breeze_cursors")
        login.set("bg_mode", "color")
        spec = login.build_spec(None)
        H._validate_login_config("plasmalogin", spec["config"])
        H._validate_greeter(spec["greeter"])
        self.assertIn("AccentColor=195,176,245", spec["greeter"]["kdeglobals"])

    def test_autologin_needs_a_user(self):
        login = plasma.PlasmaLogin()
        login.set("autologin_enable", True)
        with self.assertRaises(ValueError):
            login.build_spec(None)

    def test_reads_existing_configuration(self):
        (self.root / "plasmalogin.conf").write_text("[Greeter]\nShowClock=false\n[Autologin]\nUser=kim\nRelogin=true\n")
        values = plasma.PlasmaLogin().values
        self.assertEqual((values["show_clock"], values["autologin_user"], values["autologin_enable"], values["relogin"]),
                         (False, "kim", True, True))


class RenderedBackgroundTests(unittest.TestCase):
    def test_gradient_is_rendered_in_the_chosen_direction(self):
        from PIL import Image
        from orbits.gdm.backgrounds import render_gradient
        with tempfile.TemporaryDirectory(prefix="orbits-test-") as folder:
            for horizontal, corner in ((False, (0, 1079)), (True, (1919, 0))):
                with Image.open(render_gradient("#000000", "#ffffff", horizontal, folder)) as image:
                    self.assertLess(max(image.getpixel((0, 0))), 12)
                    self.assertGreater(min(image.getpixel(corner)), 243)
            with self.assertRaises(ValueError):
                render_gradient("red", "#ffffff", False, folder)


class PreviewTests(unittest.TestCase):
    def test_preview_never_exposes_the_users_folders(self):
        """Files placed over missing ones must not bring the real folder around them into the sandbox."""
        with tempfile.TemporaryDirectory(prefix="orbits-test-") as home, patch.object(common.Path, "home", return_value=Path(home)), \
                patch("shutil.which", return_value="/usr/bin/bwrap"), patch.object(common.subprocess, "Popen") as popen:
            (Path(home) / ".config").mkdir()
            (Path(home) / ".config/secret").write_text("private")
            common.sandboxed_preview(["greeter"], overlays=[("/x/theme", "/tmp/orbits-theme"), ("/x/globals", f"{home}/.config/kdeglobals")])
        argv = popen.call_args.args[0]
        self.assertNotIn(f"{home}/.config/secret", argv)
        self.assertEqual(argv.count("/tmp"), 1)
        self.assertIn(("--tmpfs", home), list(zip(argv, argv[1:])))

    def test_plasma_preview_shows_the_chosen_background(self):
        with tempfile.TemporaryDirectory(prefix="orbits-test-") as folder, patch.object(plasma, "EXPORT_DIR", Path(folder)), \
                patch.object(plasma, "greeter", return_value="/greeter"), patch.object(plasma, "sandboxed_preview") as preview:
            backend = plasma.PlasmaLogin()
            backend.values["bg_mode"] = "image"
            with patch.object(backend, "render_background", return_value="/cache/background.jpg"):
                _process, made = backend.preview()
            text = (made / "plasmalogin.conf").read_text()
        self.assertIn("Image=file:///tmp/orbits-background.jpg", text)
        self.assertIn("WallpaperPluginId=org.kde.image", text)
        self.assertIn(("/cache/background.jpg", "/tmp/orbits-background.jpg"), preview.call_args.kwargs["overlays"])


if __name__ == "__main__":
    unittest.main()
