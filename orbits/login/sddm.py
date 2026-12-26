"""SDDM login screen settings.

SDDM themes are independent programs with their own options. Orbits reads what each theme declares in
its theme.conf and offers only that; it never downloads SDDM themes, because they contain code.
"""
import os
from pathlib import Path
import re
import shutil
import tempfile

from orbits.kde import font_from_pango, font_to_pango
from orbits.login.common import (EXPORT_DIR, LoginBackend, choices, ini, merged, row, sandboxed_preview, section,
                                 session_choices, user_choices)

THEMES = Path("/usr/share/sddm/themes")
CONF, CONF_DIR, SYSTEM_DIR = Path("/etc/sddm.conf"), Path("/etc/sddm.conf.d"), Path("/usr/lib/sddm/sddm.conf.d")
BACKGROUND_OPTIONS = ("background", "Background", "wallpaper", "Wallpaper", "backgroundImage")
LABELS = {"showClock": "Show clock", "showlogo": "Show logo", "logo": "Logo image", "fontSize": "Font size",
          "type": "Background type", "color": "Background color"}


def config_files():
    return [*sorted(SYSTEM_DIR.glob("*")), *sorted(CONF_DIR.glob("*")), CONF]


def themes():
    out = {}
    for path in sorted(THEMES.glob("*/metadata.desktop")) if THEMES.is_dir() else []:
        info = ini(path).get("SddmGreeterTheme", {})
        preview = path.parent / info.get("Screenshot", "")
        out[path.parent.name] = {
            "id": path.parent.name, "title": info.get("Name") or path.parent.name, "author": info.get("Author", ""),
            "description": info.get("Description", ""), "path": str(path.parent), "qt6": info.get("QtVersion") == "6",
            "preview": str(preview) if preview.is_file() and preview.resolve().is_relative_to(path.parent) else ""}
    return out


def theme_options(name):
    """(declared defaults, current values) from theme.conf and theme.conf.user."""
    directory = THEMES / name
    declared = ini(directory / "theme.conf").get("General", {})
    user = {k: v[1:-1] if len(v) > 1 and v[0] == v[-1] == '"' else v
            for k, v in ini(directory / "theme.conf.user").get("General", {}).items()}
    return declared, {**declared, **{k: v for k, v in user.items() if k in declared}}


def option_row(key, default, value):
    label = LABELS.get(key) or re.sub(r"(?<=[a-z0-9])(?=[A-Z])|[_-]", " ", key).strip().capitalize()
    name = "option:" + key
    sample = value or default
    if key == "showlogo":
        return row(name, "choice", label, choices=choices({"shown": "Shown", "hidden": "Hidden"}))
    if key == "type":
        return row(name, "choice", label, choices=choices({"image": "Image", "color": "Solid color"}))
    if sample.lower() in ("true", "false"):
        return row(name, "switch", label, text_bool=True)
    if re.fullmatch(r"#[0-9a-fA-F]{6}", sample) or re.search(r"colou?r$", key, re.I):
        return row(name, "color", label, optional=True)
    if re.fullmatch(r"\d{1,4}", default):
        return row(name, "spin", label, min=0, max=9999, text_number=True)
    return row(name, "text", label)


class SddmLogin(LoginBackend):
    id = "sddm"
    defaults = {"theme": "", "cursor_theme": "", "cursor_size": 24, "font": "", "avatars": True, "autologin_enable": False,
                "autologin_user": "", "autologin_session": "", "relogin": False, "numlock": "none", "hide_users": "",
                "remember_user": True, "remember_session": True}

    def read_system(self):
        config = merged(config_files())
        theme, login, users = config.get("Theme", {}), config.get("Autologin", {}), config.get("Users", {})
        installed = themes()
        name = theme.get("Current", "")
        size = theme.get("CursorSize", "")
        true = lambda value: value.strip().lower() == "true"
        self.values.update({
            "theme": name if name in installed else next(iter(installed), ""), "cursor_theme": theme.get("CursorTheme", ""),
            "cursor_size": int(size) if size.isdigit() else 24,
            "font": font_to_pango(theme["Font"].strip('"')) if theme.get("Font") else "",
            "avatars": true(theme.get("EnableAvatars", "true")),
            "autologin_enable": bool(login.get("User")), "autologin_user": login.get("User", ""),
            "autologin_session": login.get("Session", ""), "relogin": true(login.get("Relogin", "false")),
            "numlock": config.get("General", {}).get("Numlock", "none"), "hide_users": users.get("HideUsers", ""),
            "remember_user": true(users.get("RememberLastUser", "true")),
            "remember_session": true(users.get("RememberLastSession", "true"))})
        self.load_theme()

    def load_theme(self):
        for key in [k for k in self.values if k.startswith("option:")]:
            del self.values[key]
        self.declared, current = theme_options(self.values["theme"]) if self.values["theme"] else ({}, {})
        self.values.update({"option:" + k: v for k, v in current.items()})
        self.background_option = next((k for k in BACKGROUND_OPTIONS if k in self.declared), None)
        self.current_background = current.get(self.background_option, "") if self.background_option else ""

    def set(self, key, value):
        super().set(key, value)
        if key == "theme":
            self.load_theme()

    def tabs(self):
        from orbits.gdm.model import cursor_themes
        background = self.background_rows(per_monitor=False) if self.background_option else \
            [row("", "info", "This theme has no background option",
                 "SDDM themes choose their own options. Pick another theme to change the background.")]
        options = [option_row(k, default, self.values["option:" + k]) for k, default in self.declared.items()
                   if k != self.background_option and k not in ("needsFullUserModel",)]
        clock = [r for r in options if "clock" in r["key"].lower() or "date" in r["key"].lower() or "time" in r["key"].lower()]
        rest = [r for r in options if r not in clock]
        return [
            {"id": "background", "title": "Background", "sections": [section("Background", *background)]},
            {"id": "style", "title": "Style", "sections": [
                section("Theme", row("theme", "themes", "SDDM theme", "Installed themes", choices=[
                    {"value": t["id"], "label": t["title"], "preview": t["preview"], "detail": t["author"]}
                    for t in themes().values()]),
                    row("cursor_theme", "choice", "Pointer theme", choices=choices(
                        [("", "Default"), *((c, c) for c in cursor_themes())])),
                    row("cursor_size", "spin", "Pointer size", min=16, max=128, step=8),
                    row("font", "font", "Font")),
                *([section("Theme options", *rest, subtitle="Offered by the selected theme")] if rest else [])]},
            {"id": "clock", "title": "Clock", "sections": [section("Clock", *(clock or [
                row("", "info", "This theme has no clock options", "The selected SDDM theme controls its own clock.")]))]},
            {"id": "login", "title": "Login", "sections": [
                section("Users", row("avatars", "switch", "Show profile pictures"),
                        row("hide_users", "text", "Hidden users", "Comma-separated user names"),
                        row("remember_user", "switch", "Remember the last user"),
                        row("remember_session", "switch", "Remember the last session")),
                section("Automatic login",
                        row("autologin_enable", "switch", "Log in automatically", "Anyone who starts this computer can use the account"),
                        row("autologin_user", "choice", "User", choices=user_choices("Choose a user"), when={"autologin_enable": [True]}),
                        row("autologin_session", "choice", "Session", choices=session_choices("Last used"), when={"autologin_enable": [True]}),
                        row("relogin", "switch", "Log in again after logging out", when={"autologin_enable": [True]}))]},
            {"id": "system", "title": "System", "sections": [section(
                "Keyboard", row("numlock", "choice", "Num Lock at login", choices=choices(
                    {"none": "Leave unchanged", "on": "On", "off": "Off"})))]},
        ]

    def limitations(self):
        if not themes():
            return ["No SDDM themes are installed."]
        return []

    def build_spec(self, background):
        v = self.values
        if v["autologin_enable"] and not v["autologin_user"]:
            raise ValueError("Choose who to log in automatically")
        users = [u.strip() for u in v["hide_users"].split(",") if u.strip()]
        login = v["autologin_enable"]
        yes = lambda value: "true" if value else "false"
        config = {
            "Theme": {"Current": v["theme"], "CursorTheme": v["cursor_theme"] or None, "CursorSize": str(int(v["cursor_size"])),
                      "Font": font_from_pango(v["font"]) if v["font"] else None, "EnableAvatars": yes(v["avatars"])},
            "Autologin": {"User": v["autologin_user"] if login else None, "Session": v["autologin_session"] or None if login else None,
                          "Relogin": yes(login and v["relogin"])},
            "General": {"Numlock": v["numlock"]},
            "Users": {"HideUsers": ",".join(users) or None, "RememberLastUser": yes(v["remember_user"]),
                      "RememberLastSession": yes(v["remember_session"])}}
        options = {k: v["option:" + k] for k, default in self.declared.items()
                   if k != self.background_option and v["option:" + k] != default}
        spec = {"config": config, "theme_options": options, "background": background,
                "background_option": self.background_option}
        if background and "type" in self.declared:
            options["type"] = "image"
        if not background:
            spec["keep_background"] = self.current_background
        return spec

    def preview(self):
        """The real theme with the current choices, in SDDM's own test mode."""
        directory = THEMES / self.values["theme"]
        qt6 = themes()[self.values["theme"]]["qt6"]
        greeter = shutil.which("sddm-greeter-qt6" if qt6 else "sddm-greeter")
        if not greeter:
            raise RuntimeError("SDDM's greeter for this theme is not installed")
        spec = self.build_spec(self.render_background())
        options = dict(spec["theme_options"])
        overlays = []
        if spec["background"] and self.background_option:
            options[self.background_option] = "/tmp/orbits-background.jpg"
            overlays.append((spec["background"], "/tmp/orbits-background.jpg"))
        folder = Path(tempfile.mkdtemp(prefix="sddm-", dir=EXPORT_DIR))
        copy = folder / "theme"
        shutil.copytree(directory, copy, symlinks=True)
        (copy / "theme.conf.user").write_text("[General]\n" + "".join(
            f'{k}="{v}"\n' for k, v in options.items() if not re.search(r'[\n"\\]', str(v))))
        overlays += [(copy, "/tmp/orbits-theme")]
        process = sandboxed_preview([greeter, "--test-mode", "--theme", "/tmp/orbits-theme"], overlays=overlays)
        return process, folder
