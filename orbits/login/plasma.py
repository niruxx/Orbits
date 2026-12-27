"""Plasma Login Manager settings (/etc/plasmalogin.conf and the greeter account's appearance)."""
from pathlib import Path
import re
import shutil
import tempfile

from orbits import kde
from orbits.login.common import (EXPORT_DIR, LoginBackend, choices, merged, row, sandboxed_preview, section, session_choices,
                                 user_choices)

CONF = Path("/etc/plasmalogin.conf")
SOURCES = [Path("/usr/lib/plasmalogin/defaults.conf")]
SOURCE_DIRS = [Path("/usr/lib/plasmalogin/plasmalogin.conf.d"), Path("/etc/plasmalogin.conf.d")]
GREETERS = ("/usr/lib/plasma-login-greeter", "/usr/libexec/plasma-login-greeter")
IMAGE = "Greeter][Wallpaper][org.kde.image][General"
COLOR = "Greeter][Wallpaper][org.kde.color][General"
FILLS = {"2": "Fill the screen", "1": "Fit inside", "0": "Stretch", "3": "Tile", "6": "Center"}


def greeter():
    return next((p for p in GREETERS if Path(p).is_file()), None)


def _supports(name):
    path = greeter()
    try:
        return path is not None and name.encode() in Path(path).read_bytes()
    except OSError:
        return False


class PlasmaLogin(LoginBackend):
    id = "plasmalogin"
    native_color = True
    defaults = {"fill": "2", "show_clock": True, "sync_appearance": False, "color_scheme": "", "accent": "", "icon_theme": "",
                "cursor_theme": "", "cursor_size": 24, "font": "", "preselected_user": "", "preselected_session": "",
                "autologin_enable": False, "autologin_user": "", "autologin_session": "", "relogin": False,
                "screen_off": 30, "numlock": "unchanged"}
    # The greeter account's folder is private, so its appearance is remembered here instead of read back.
    remembered = ("sync_appearance", "color_scheme", "accent", "icon_theme", "cursor_theme", "cursor_size", "font", "numlock")

    def read_system(self):
        config = merged([*SOURCES, *(p for d in SOURCE_DIRS for p in sorted(d.glob("*"))), CONF])
        greet, login = config.get("Greeter", {}), config.get("Autologin", {})
        true = lambda value: value.strip().lower() in ("true", "1")
        self.values.update({
            "fill": config.get(IMAGE, {}).get("FillMode", "2"), "show_clock": true(greet.get("ShowClock", "true")),
            "preselected_user": greet.get("PreselectedUser", ""), "preselected_session": greet.get("PreselectedSession", ""),
            "autologin_enable": bool(login.get("User")), "autologin_user": login.get("User", ""),
            "autologin_session": login.get("Session", ""), "relogin": true(login.get("Relogin", "false"))})
        timeout = greet.get("ScreenOffTimeout", "")
        self.values["screen_off"] = int(timeout) if timeout.isdigit() else 30
        self.current_background = config.get(IMAGE, {}).get("Image", "").removeprefix("file://")
        self.values.update({k: self.store.data[k] for k in self.remembered if k in self.store.data})
        self.supports_timeout = _supports("ScreenOffTimeout")

    def save_choices(self):
        self.store.data.update({k: self.values[k] for k in self.remembered})
        super().save_choices()

    def reset(self):
        for key in self.remembered:
            self.store.data.pop(key, None)
        super().reset()

    def use_desktop_appearance(self):
        """Copy the current Plasma session's look into the editor."""
        interface = kde.KdeInterface()
        self.values.update(sync_appearance=True, color_scheme=kde.current_color_scheme(), accent=kde.current_accent(),
                           icon_theme=interface.get_string("icon-theme"), cursor_theme=interface.get_string("cursor-theme"),
                           cursor_size=interface.get_value("cursor-size").unpack(), font=interface.get_string("font-name"))

    def tabs(self):
        from orbits.gdm.model import cursor_themes, icon_themes
        when = {"sync_appearance": [True]}
        background = self.background_rows(per_monitor=False)
        return [
            {"id": "background", "title": "Background", "sections": [section(
                "Background", *background, row("fill", "choice", "Positioning", choices=choices(FILLS), when={"bg_mode": ["image"]}))]},
            {"id": "style", "title": "Style", "sections": [section(
                "Appearance",
                row("sync_appearance", "switch", "Customize the login appearance",
                    "Off keeps whatever the login screen already uses"),
                row("use_desktop", "button", "Match my desktop", "Fill in your current Plasma look", action="useDesktop"),
                row("color_scheme", "choice", "Color scheme", choices=choices(
                    [("", "Default"), *((n, n) for n in sorted(kde.color_schemes()))]), when=when),
                row("accent", "color", "Accent color", optional=True, when=when),
                row("icon_theme", "choice", "Icon theme", choices=choices([("", "Default"), *((n, n) for n in icon_themes())]), when=when),
                row("cursor_theme", "choice", "Pointer theme", choices=choices([("", "Default"), *((n, n) for n in cursor_themes())]), when=when),
                row("cursor_size", "spin", "Pointer size", min=16, max=128, step=8, when=when),
                row("font", "font", "Font", when=when))]},
            {"id": "clock", "title": "Clock", "sections": [section(
                "Clock", row("show_clock", "switch", "Show the clock"),
                row("", "info", "Clock style", "Plasma Login Manager draws the clock with the font chosen under Style."))]},
            {"id": "login", "title": "Login", "sections": [
                section("Preselection",
                        row("preselected_user", "choice", "User", choices=user_choices("Last used")),
                        row("preselected_session", "choice", "Session", choices=session_choices("Last used"))),
                section("Automatic login",
                        row("autologin_enable", "switch", "Log in automatically", "Anyone who starts this computer can use the account"),
                        row("autologin_user", "choice", "User", choices=user_choices("Choose a user"), when={"autologin_enable": [True]}),
                        row("autologin_session", "choice", "Session", choices=session_choices("Default"), when={"autologin_enable": [True]}),
                        row("relogin", "switch", "Log in again after logging out", when={"autologin_enable": [True]}))]},
            {"id": "system", "title": "System", "sections": [section(
                "Keyboard and screen",
                row("numlock", "choice", "Num Lock at login", choices=choices(
                    {"unchanged": "Leave unchanged", "on": "On", "off": "Off"}), when=when),
                row("screen_off", "spin", "Turn the screen off after", min=0, max=3600, step=10, unit="s")
                if self.supports_timeout else None,
                row("", "info", "Screen layout and scale",
                    "System Settings → Login Screen can copy your monitor layout to the login screen."))]},
        ]

    def limitations(self):
        return []

    def greeter_files(self):
        v = self.values
        if not v["sync_appearance"]:
            return None
        files = {"kdeglobals": [], "kcminputrc": [], "plasmarc": []}
        general = []
        if v["color_scheme"]:
            path = kde.color_schemes().get(v["color_scheme"])
            if path is None:
                raise ValueError("The selected color scheme is not installed")
            scheme = kde.read_scheme(path)
            general.append(f"ColorScheme={v['color_scheme']}")
            files["kdeglobals"] += [line for line in kde.scheme_text({**scheme, "name": v["color_scheme"]}, v["color_scheme"]).splitlines()[5:]]
        if v["accent"]:
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", v["accent"]):
                raise ValueError("Invalid accent color")
            general.append("AccentColor=" + ",".join(str(int(v["accent"][i:i + 2], 16)) for i in (1, 3, 5)))
        if v["font"]:
            general.append("font=" + kde.font_from_pango(v["font"]))
        if general:
            files["kdeglobals"] = ["[General]", *general, *files["kdeglobals"]]
        if v["icon_theme"]:
            files["kdeglobals"] += ["[Icons]", f"Theme={v['icon_theme']}"]
        if v["cursor_theme"]:
            files["kcminputrc"] += ["[Mouse]", f"cursorTheme={v['cursor_theme']}", f"cursorSize={int(v['cursor_size'])}"]
        if v["numlock"] != "unchanged":
            files["kcminputrc"] += ["[Keyboard]", f"NumLock={0 if v['numlock'] == 'on' else 1}"]
        return {name: "\n".join(lines) + "\n" for name, lines in files.items() if lines}

    def build_spec(self, background):
        v = self.values
        login = v["autologin_enable"]
        if login and not v["autologin_user"]:
            raise ValueError("Choose who to log in automatically")
        config = {
            "Greeter": {"ShowClock": "true" if v["show_clock"] else "false", "PreselectedUser": v["preselected_user"] or None,
                        "PreselectedSession": v["preselected_session"] or None},
            "Autologin": {"User": v["autologin_user"] if login else None, "Session": v["autologin_session"] or None if login else None,
                          "Relogin": "true" if login and v["relogin"] else None}}
        if self.supports_timeout:
            config["Greeter"]["ScreenOffTimeout"] = str(int(v["screen_off"]))
        spec = {"config": config, "background": background, "greeter": self.greeter_files()}
        if background:
            config[IMAGE] = {"FillMode": v["fill"] if v["bg_mode"] == "image" else "0"}
        elif v["bg_mode"] == "color":
            config["Greeter"]["WallpaperPluginId"] = "org.kde.color"
            config[COLOR] = {"Color": ",".join(str(int(v["bg_color"][i:i + 2], 16)) for i in (1, 3, 5))}
        else:
            spec["keep_background"] = self.current_background
        return spec

    def preview(self):
        """The real greeter in its own test mode, reading a temporary copy of the settings."""
        path = greeter()
        if not path:
            raise RuntimeError("Plasma Login Manager's greeter is not installed")
        spec = self.build_spec(self.render_background())
        overlays = []
        if spec["background"]:  # the privileged helper fills these in when settings are applied
            spec["config"]["Greeter"]["WallpaperPluginId"] = "org.kde.image"
            spec["config"][IMAGE]["Image"] = "file:///tmp/orbits-background.jpg"
            overlays.append((spec["background"], "/tmp/orbits-background.jpg"))
        folder = Path(tempfile.mkdtemp(prefix="plasmalogin-", dir=EXPORT_DIR))
        lines = []
        for group, keys in spec["config"].items():
            lines += [f"[{group}]", *(f"{k}={v}" for k, v in keys.items() if v is not None and group != "Autologin")]
        (folder / "plasmalogin.conf").write_text("\n".join(lines) + "\n")
        overlays.append((folder / "plasmalogin.conf", str(CONF)))
        for name, text in (spec["greeter"] or {}).items():
            (folder / name).write_text(text)
            overlays.append((folder / name, str(Path.home() / ".config" / name)))
        return sandboxed_preview([path, "--test"], overlays=overlays), folder
