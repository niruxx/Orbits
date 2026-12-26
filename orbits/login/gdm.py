"""GDM settings from orbits.gdm behind the interface shared with the other login managers."""
import copy
import os
from pathlib import Path
import tempfile

from orbits.gdm import model as gm
from orbits.login.common import choices, row, section

WEIGHTS = {200: "Thin", 300: "Light", 400: "Regular", 500: "Medium", 700: "Bold", 800: "Heavy", 900: "Black"}
# Editor switches that stand for "use the default" values in the model.
DERIVED = {"panel_custom": lambda m: m.get("panel_opacity", -1) >= 0, "clock_custom": lambda m: bool(m.get("clock_size"))}


def pretty(value):
    return str(value).replace("-", " ").replace("_", " ").title()


class GdmLogin:
    id = "gdm"

    def __init__(self):
        self.model = gm.GdmModel()
        users = [u for u, _ in gm.login_users()]
        if self.model.get("autologin_user") not in users and users:
            self.model.values["autologin_user"] = users[0]

    @property
    def values(self):
        m = self.model
        return {**m.values, **{k: f(m) for k, f in DERIVED.items()}, "clock_size": m.get("clock_size") or 6.5,
                "clock_weight": m.get("clock_weight") or 800, "panel_opacity": max(0, m.get("panel_opacity", -1))}

    def set(self, key, value):
        m = self.model
        if key == "panel_custom":
            m.set("panel_opacity", 100 if value else -1)
        elif key == "clock_custom":
            m.set("clock_size", 6.5 if value else 0.0)
            m.set("clock_weight", 800 if value else 0)
        elif key in gm.THEME_DEFAULTS or m.dkey(key) is not None:
            default = gm.THEME_DEFAULTS.get(key, m.get(key))
            if isinstance(default, bool):
                value = bool(value)
            elif isinstance(default, int):
                value = int(round(value))
            elif isinstance(default, float):
                value = float(value)
            m.set(key, value)
        else:
            raise KeyError(key)

    def load(self, values):
        for key, value in values.items():
            if key in gm.THEME_DEFAULTS or self.model.dkey(key) is not None:
                self.model.set(key, value)

    def tabs(self):
        m = self.model
        image, colored = {"bg_mode": ["image"]}, {"bg_mode": ["color", "gradient"]}

        def has(key, *args, **extra):
            return row(key, *args, **extra) if m.has(key) else None

        def enum(key, label):
            return row(key, "choice", label, choices=choices([(v, pretty(v)) for v in gm.enum_choices(m.dkey(key))])) if m.has(key) else None

        def named(key, label, names):
            current = m.get(key)  # keep a theme that is set but not installed selectable
            return has(key, "choice", label, choices=choices([(n, n) for n in names] + ([] if current in names else [(current, str(current))])))
        custom_clock = {"clock_custom": [True]}
        return [
            {"id": "background", "title": "Background", "sections": [
                section("Login background",
                        row("bg_mode", "choice", "Type", choices=choices({"default": "GNOME Default", "image": "Image", "color": "Solid Color", "gradient": "Gradient"})),
                        row("bg_image", "image", "Image", when=image),
                        row("bg_blur", "slider", "Blur", "Soften the image", min=0, max=100, unit="px", when=image),
                        row("bg_dim", "slider", "Dim", "Darken for better contrast", min=0, max=90, unit="%", when=image),
                        row("bg_color", "color", "Color", when=colored),
                        row("bg_color2", "color", "Second color", when={"bg_mode": ["gradient"]}),
                        row("bg_gradient", "choice", "Direction", choices=choices({"vertical": "Vertical", "horizontal": "Horizontal"}), when={"bg_mode": ["gradient"]}),
                        row("bg_image_light", "image", "Light background", "Empty uses the main image", when=image),
                        row("bg_image_dark", "image", "Dark background", "Empty uses the main image", when=image),
                        row("bg_monitors", "monitors", "Per-monitor backgrounds",
                            "GDM must use the same display layout; reapply after changing it. Empty choices use the main images.", variants=True, when=image))]},
            {"id": "style", "title": "Style", "sections": [
                section("Appearance", enum("color_scheme", "Style"),
                        has("accent_color", "swatches", "Accent color", choices=[{"value": a, "label": a.title(), "color": gm.ACCENT_HEX[a]} for a in gm.ACCENTS]),
                        row("panel_custom", "switch", "Custom panel opacity"),
                        row("panel_opacity", "slider", "Opacity", "0 is transparent; 100 is opaque", min=0, max=100, unit="%", when={"panel_custom": [True]}),
                        row("text_color", "color", "Custom text color", "Login dialog and lock screen clock", optional=True)),
                section("Themes and fonts", has("font_name", "font", "Interface font"),
                        has("text_scaling", "spin", "Text scaling", min=.5, max=3, step=.05, decimals=2),
                        named("icon_theme", "Icon theme", gm.icon_themes()), named("cursor_theme", "Pointer theme", gm.cursor_themes()),
                        has("cursor_size", "choice", "Pointer size", choices=choices([(n, f"{n} px") for n in sorted({24, 32, 48, 64, 96, m.get("cursor_size") or 24})])),
                        has("enable_animations", "switch", "Animations"), subtitle="Only themes installed system-wide (in /usr/share) are available to GDM.")]},
            {"id": "clock", "title": "Clock", "sections": [
                section("Top bar", has("clock_format", "choice", "Time format", choices=choices({"24h": "24-hour", "12h": "AM / PM"})),
                        has("clock_show_date", "switch", "Show date"), has("clock_show_weekday", "switch", "Show weekday"),
                        has("clock_show_seconds", "switch", "Show seconds"), has("show_battery_percentage", "switch", "Show battery percentage")),
                section("Lock screen clock", row("clock_custom", "switch", "Custom clock style"),
                        row("clock_size", "spin", "Size", "In em; GNOME's default is 6.5", min=3, max=14, step=.25, decimals=2, when=custom_clock),
                        row("clock_weight", "choice", "Weight", choices=choices(WEIGHTS), when=custom_clock),
                        row("clock_font", "text", "Clock font family", "Use a system-wide font family; leave empty for the default"),
                        subtitle="The big clock on GNOME's lock screen. Switch the preview to “Lock Screen” to see it.")]},
            {"id": "login", "title": "Login", "sections": [
                section("Branding", row("logo", "image", "Logo", "Shown at the bottom of the login screen", logo=True),
                        has("banner_enable", "switch", "Welcome message", "Text shown above the login prompt"),
                        has("banner_text", "text", "Message", when={"banner_enable": [True]})),
                section("Behaviour", has("disable_user_list", "switch", "Hide user list", "Users must type their username"),
                        has("disable_restart_buttons", "switch", "Hide power buttons", "Remove restart and shut down from the login screen")),
                section("Authentication methods", has("password_auth", "switch", "Password"), has("fingerprint_auth", "switch", "Fingerprint"),
                        has("smartcard_auth", "switch", "Smart card")),
                section("Automatic login", row("autologin_enable", "switch", "Log in automatically"),
                        row("autologin_user", "choice", "User", choices=choices([(u, f"{full} ({u})" if full != u else u) for u, full in gm.login_users()]),
                            when={"autologin_enable": [True]}),
                        row("wayland", "switch", "Use Wayland", "Turn off to force the X11 login screen"),
                        subtitle="Skips the login screen entirely on boot. Use with care.")]},
            {"id": "system", "title": "System", "sections": [
                section("Touchpad and mouse", has("tap_to_click", "switch", "Tap to click"), has("natural_scroll", "switch", "Natural scrolling"),
                        has("mouse_speed", "slider", "Mouse speed", min=-1, max=1, step=.05, decimals=2)),
                section("Power", enum("power_button", "Power button action"), enum("sleep_ac", "When idle (plugged in)"),
                        enum("sleep_battery", "When idle (on battery)"), has("night_light", "switch", "Night light")),
                section("Accessibility", has("screen_keyboard", "switch", "Screen keyboard"), has("screen_reader", "switch", "Screen reader")),
                section("System updates", row("auto_reapply", "switch", "Reapply theme after updates"),
                        subtitle="Keep the applied login theme after package updates. Uses pacman/apt hooks and a systemd watcher for DNF/RPM updates. Takes effect on Apply.")]},
        ]

    def limitations(self):
        return []

    def update_reset_theme(self):
        """True when a system update replaced the theme Orbits applied."""
        from gi.repository import GLib
        from orbits.gdm import helper
        if not self.model.store.get("applied_theme"):
            return False
        try:
            return not helper.is_ours(helper.active_theme_file())
        except (OSError, GLib.Error):
            return True

    def snapshot(self):
        """An independent copy: later edits must not change an apply in progress."""
        other = copy.copy(self)
        other.model = copy.copy(self.model)
        other.model.values = copy.deepcopy(self.model.values)
        return other

    def write_spec(self):
        from orbits.gdm.backgrounds import render_backgrounds
        return self.model.write_spec(render_backgrounds(self.model.values, gm.EXPORT_DIR))

    def save_choices(self):
        v = self.model.values
        self.model.set("applied_theme", bool(v.get("bg_mode") != "default" or v.get("text_color") or v.get("clock_size") or
                                             v.get("clock_weight") or v.get("clock_font") or v.get("panel_opacity", -1) >= 0))

    def reset(self):
        self.model.reset_theme_values()
        self.model.set("applied_theme", False)
        self.model = gm.GdmModel()

    def preview(self):
        from orbits.gdm.backgrounds import render_backgrounds
        from orbits.gdm.preview import PreviewSession
        directory = tempfile.TemporaryDirectory(prefix="orbits-greeter-")
        try:
            return PreviewSession(self.model.build_spec(render_backgrounds(self.model.values, directory.name)), directory)
        except Exception:
            directory.cleanup()
            raise

    @staticmethod
    def installed():
        import shutil
        return bool(shutil.which("gdm")) or os.path.exists("/usr/sbin/gdm3") or Path("/usr/sbin/gdm").exists()
