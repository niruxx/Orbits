"""KDE Plasma adapter: colors, themes, fonts, wallpapers and the lock screen.

Values are read straight from Plasma's layered configuration files and written with Plasma's own
tools, so running applications are notified. Nothing here ever runs shell command text.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+ ()-]{0,100}$")
SCHEME_GROUPS = ("View", "Window", "Button", "Selection", "Tooltip", "Complementary", "Header", "Header][Inactive")
SCHEME_KEYS = ("BackgroundNormal", "BackgroundAlternate", "ForegroundNormal", "ForegroundInactive", "ForegroundActive",
               "ForegroundLink", "ForegroundVisited", "ForegroundNegative", "ForegroundNeutral", "ForegroundPositive",
               "DecorationFocus", "DecorationHover")
WM_KEYS = ("activeBackground", "activeForeground", "inactiveBackground", "inactiveForeground", "activeBlend",
           "inactiveBlend")
FILL_MODES = {"zoom": ("2", "preserveAspectCrop"), "scaled": ("1", "preserveAspectFit"),
              "stretched": ("0", "stretch"), "wallpaper": ("3", "tile"), "centered": ("6", "pad")}


def config_home():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def data_home():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")


def data_dirs():
    system = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    return [data_home(), *(Path(p) for p in system.split(":") if p.startswith("/"))]


def _run(argv, timeout=20):
    if not shutil.which(argv[0]):
        raise RuntimeError(f"{Path(argv[0]).name} is not installed")
    result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip() or f"{Path(argv[0]).name} failed")
    return result.stdout


# ---------------------------------------------------------------- configuration files
def parse(text):
    """KConfig text -> {"Group][Sub": {key: value}}. Localized and flagged keys keep their base name."""
    groups, current = {}, ""
    for line in text.splitlines():
        line = line.strip()
        if not line or line[0] in "#;":
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
        elif "=" in line:
            key, value = line.split("=", 1)
            groups.setdefault(current, {})[re.sub(r"\[\$\w+\]$", "", key.strip())] = value.strip()
    return groups


def _layers(name):
    system = os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg"
    # Global Themes store their defaults in ~/.config/kdedefaults, below the user's own choices.
    return [*(Path(p) / name for p in reversed(system.split(":")) if p.startswith("/")),
            config_home() / "kdedefaults" / name, config_home() / name]


def read(name, group, key, default=""):
    value = default
    for path in _layers(name):
        try:
            value = parse(path.read_text(errors="replace")).get(group, {}).get(key, value)
        except OSError:
            continue
    return value


def write(name, group, key, value):
    argv = ["kwriteconfig6", "--file", name]
    for part in group.split("]["):
        argv += ["--group", part]
    argv += ["--key", key]
    if value is None:
        argv += ["--delete", ""]
    else:
        # An option-like value must stay a value.
        argv += ["--", str(value)]
    argv.insert(1, "--notify")
    _run(argv)


# ---------------------------------------------------------------- fonts
def font_to_pango(value):
    """"Noto Sans,10,-1,5,700,1,…" -> "Noto Sans Bold Italic 10"."""
    parts = value.split(",")
    if len(parts) < 2:
        return "Noto Sans 10"
    weight, italic = "", ""
    if len(parts) > 5:
        try:
            number = int(parts[4])
        except ValueError:
            number = 400
        if number <= 99:  # Qt 5 used a 0-99 scale.
            number = {50: 400, 57: 500, 63: 600, 75: 700, 81: 800, 87: 900}.get(number, 400)
        weight = {300: " Light", 500: " Medium", 600: " Semi-Bold", 700: " Bold"}.get(number, "")
        italic = " Italic" if parts[5] in ("1", "2") else ""
    try:
        size = float(parts[1])
    except ValueError:
        size = 10
    return f"{parts[0]}{weight}{italic} {size:g}"


def font_from_pango(value):
    value = re.sub(r"\s+@.*$", "", value)  # Plasma's font string cannot carry Pango axis values.
    match = re.fullmatch(r"(.*?)\s+(\d+(?:\.\d+)?)", value.strip())
    family, size = (match[1], float(match[2])) if match else (value.strip(), 10)
    weight = 400
    italic = 0
    if family.endswith(" Italic"):
        family, italic = family[:-7], 1
    for name, number in ((" Semi-Bold", 600), (" Bold", 700), (" Medium", 500), (" Light", 300)):
        if family.endswith(name):
            family, weight = family[:-len(name)], number
            break
    if not family or any(c in family for c in ",\n[]="):
        raise ValueError("Invalid font family")
    return f"{family},{size:g},-1,5,{weight},{italic},0,0,0,0,0,0,0,0,0,1"


# ---------------------------------------------------------------- installed looks
def _found(relative, pattern):
    seen = {}
    for base in data_dirs():
        try:
            entries = sorted((base / relative).glob(pattern))
        except OSError:
            continue
        for path in entries:
            seen.setdefault(path.stem if path.is_file() else path.name, path)
    return seen


def color_schemes():
    return _found("color-schemes", "*.colors")


def desktop_themes():
    return {name: path for name, path in _found("plasma/desktoptheme", "*").items() if path.is_dir()}


def global_themes():
    """Installed Global Themes."""
    out = []
    for name, path in _found("plasma/look-and-feel", "*").items():
        if not (path / "contents").is_dir():
            continue
        title = name
        try:
            title = json.loads((path / "metadata.json").read_text())["KPlugin"]["Name"]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        preview = next((p for p in (path / "contents/previews/preview.png",
                                    path / "contents/previews/fullscreenpreview.jpg") if p.is_file()), None)
        out.append({"id": name, "title": str(title), "path": str(path), "preview": str(preview or "")})
    return sorted(out, key=lambda t: t["title"].lower())


def _color(value):
    parts = value.split(",")
    if len(parts) not in (3, 4) or any(not p.strip().isdigit() or int(p) > 255 for p in parts):
        return None
    return tuple(int(p) for p in parts[:3])


def read_scheme(path):
    """Validate a .colors file and keep only the color data Orbits understands."""
    path = Path(path)
    if path.stat().st_size > 1024**2:
        raise ValueError("Color scheme is too large")
    groups = parse(path.read_text(encoding="utf-8", errors="strict"))
    out = {}
    for group in SCHEME_GROUPS:
        values = {k: c for k, v in groups.get("Colors:" + group, {}).items()
                  if k in SCHEME_KEYS and (c := _color(v))}
        if values:
            out[group] = values
    if "BackgroundNormal" not in out.get("Window", {}) or "ForegroundNormal" not in out["Window"]:
        raise ValueError("This is not a Plasma color scheme")
    name = groups.get("General", {}).get("Name") or path.stem
    wm = {k: c for k, v in groups.get("WM", {}).items() if k in WM_KEYS and (c := _color(v))}
    return {"name": "".join(c for c in name if c.isprintable())[:100], "colors": out, "wm": wm}


def scheme_text(scheme, identifier):
    lines = ["# Written by Orbits", "[General]", f"ColorScheme={identifier}", f"Name={scheme['name']}", ""]
    for group, values in scheme["colors"].items():
        lines += [f"[Colors:{group}]", *(f"{k}={','.join(map(str, c))}" for k, c in values.items()), ""]
    if scheme["wm"]:
        lines += ["[WM]", *(f"{k}={','.join(map(str, c))}" for k, c in scheme["wm"].items()), ""]
    return "\n".join(lines)


def scheme_swatches(path):
    try:
        colors = read_scheme(path)["colors"]
    except (OSError, ValueError):
        return []
    picks = [("Window", "BackgroundNormal"), ("View", "BackgroundNormal"), ("Button", "BackgroundNormal"),
             ("Selection", "BackgroundNormal"), ("Window", "ForegroundNormal")]
    return ["#%02x%02x%02x" % colors[g][k] for g, k in picks if k in colors.get(g, {})]


def palette_scheme(palette, name):
    """An App Colors palette variant as a Plasma color scheme."""
    from orbits.palettes import rgb

    def c(value):
        return tuple(round(v * 255) for v in rgb(value))

    def mix(a, b, t):
        return tuple(round(x + (y - x) * t) for x, y in zip(a, b))
    p = {role: c(value) for role, value in palette.items()}
    fg, accent = p["window_fg"], p["accent"]
    luminance = sum(v * w for v, w in zip(accent, (0.299, 0.587, 0.114)))
    on_accent = (0, 0, 0) if luminance > 140 else (255, 255, 255)

    def group(background, text=fg):
        return {"BackgroundNormal": background, "BackgroundAlternate": mix(background, text, 0.05),
                "ForegroundNormal": text, "ForegroundInactive": mix(text, background, 0.35),
                "ForegroundActive": accent, "ForegroundLink": accent, "ForegroundVisited": mix(accent, text, 0.35),
                "ForegroundNegative": p["destructive"], "ForegroundNeutral": (217, 164, 65),
                "ForegroundPositive": (87, 169, 107), "DecorationFocus": accent, "DecorationHover": accent}
    colors = {"View": group(p["view_bg"]), "Window": group(p["window_bg"]),
              "Button": group(p["card_bg"]), "Selection": group(accent, on_accent),
              "Tooltip": group(p["popover_bg"]), "Complementary": group(p["sidebar_bg"]),
              "Header": group(p["headerbar_bg"])}
    header = p["headerbar_bg"]
    wm = {"activeBackground": header, "activeForeground": fg, "inactiveBackground": p["window_bg"],
          "inactiveForeground": mix(fg, header, 0.4), "activeBlend": header, "inactiveBlend": p["window_bg"]}
    return {"name": name, "colors": colors, "wm": wm}


# ---------------------------------------------------------------- current values and changes
def current_color_scheme():
    return read("kdeglobals", "General", "ColorScheme", "BreezeLight")


def current_accent():
    """The accent the user chose as #rrggbb, or "" when it follows the color scheme."""
    color = _color(read("kdeglobals", "General", "AccentColor"))
    return "#%02x%02x%02x" % color if color else ""


def apply_color_scheme(name, accent=None):
    path = color_schemes().get(name)
    if path is None:
        raise RuntimeError("Color scheme is not installed")
    read_scheme(path)
    if name != current_color_scheme():
        _run(["plasma-apply-colorscheme", "--", name])
    if accent is not None:
        apply_accent(accent)


def apply_accent(accent):
    if accent:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
            raise ValueError("Invalid accent color")
        _run(["plasma-apply-colorscheme", "--accent-color", accent])
    else:
        write("kdeglobals", "General", "AccentColor", None)


def current_desktop_theme():
    return read("plasmarc", "Theme", "name", "default")


def apply_desktop_theme(name):
    if name not in desktop_themes():
        raise RuntimeError("Plasma theme is not installed")
    if name != current_desktop_theme():
        _run(["plasma-apply-desktoptheme", "--", name])


def current_global_theme():
    return read("kdeglobals", "KDE", "LookAndFeelPackage", "org.kde.breeze.desktop")


def _apply_global_theme(name):
    if name not in {t["id"] for t in global_themes()}:
        raise RuntimeError("Global Theme is not installed")
    _run(["plasma-apply-lookandfeel", "--apply", name], timeout=60)


def apply_global_theme(name):
    from orbits.undo import reversible
    return reversible("Global Theme applied")(_apply_global_theme)(name)


def icon_tool():
    for path in ("/usr/lib/plasma-changeicons", "/usr/libexec/plasma-changeicons",
                 *(str(p) for p in Path("/usr/lib").glob("*/libexec/plasma-changeicons"))):
        if os.access(path, os.X_OK):
            return path
    return None


def apply_icon_theme(name):
    if not NAME_RE.fullmatch(name):
        raise ValueError("Invalid icon theme name")
    if tool := icon_tool():
        _run([tool, name], timeout=60)
    else:
        write("kdeglobals", "Icons", "Theme", name)


def cursor_link(name):
    """(link, theme) for a cursor theme in the user's data folder, where Plasma's cursor tool may not look."""
    return Path.home() / ".icons" / name, data_home() / "icons" / name


def _expose_cursor(name):
    link, theme = cursor_link(name)
    if not (theme / "cursors").is_dir() or link.exists():
        return
    if link.is_symlink():  # left behind by a removed theme
        link.unlink()
    link.parent.mkdir(exist_ok=True)
    link.symlink_to(theme)


def forget_cursor(name):
    """Remove the link made for a theme that is being uninstalled, and nothing else."""
    link, theme = cursor_link(name)
    if link.is_symlink() and Path(os.readlink(link)) == theme:
        link.unlink()


def apply_cursor(name, size=None):
    if not NAME_RE.fullmatch(name):
        raise ValueError("Invalid cursor theme name")
    _expose_cursor(name)
    argv = ["plasma-apply-cursortheme", *(["--size", str(int(size))] if size else []), "--", name]
    _run(argv)


def gtk_theme():
    return parse(_text(config_home() / "gtk-3.0/settings.ini")).get("Settings", {}).get("gtk-theme-name", "Breeze")


def _text(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def apply_gtk_theme(name):
    from gi.repository import Gio, GLib
    try:
        Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
            "org.kde.GtkConfig", "/GtkConfig", "org.kde.GtkConfig", "setGtkTheme",
            GLib.Variant("(s)", (name,)), None, Gio.DBusCallFlags.NONE, 5000, None)
    except GLib.Error as error:
        raise RuntimeError("Plasma's GTK settings service is unavailable (install kde-gtk-config)") from error


# ---------------------------------------------------------------- wallpaper
def _script(code):
    from gi.repository import Gio, GLib
    try:
        reply = Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
            "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript",
            GLib.Variant("(s)", (code,)), GLib.VariantType("(s)"), Gio.DBusCallFlags.NONE, 10000, None)
    except GLib.Error as error:
        raise RuntimeError("Plasma Shell is not responding") from error
    return reply.unpack()[0]


def wallpapers():
    """Every desktop's wallpaper plugin and image, so a change can be undone exactly."""
    return json.loads(_script("""
var out = [];
desktops().forEach(function (d) {
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    out.push({id: d.id, plugin: d.wallpaperPlugin, image: String(d.readConfig("Image", "")),
              fill: String(d.readConfig("FillMode", "2"))});
});
print(JSON.stringify(out));"""))


def restore_wallpapers(saved):
    _script("var saved = " + json.dumps(saved) + """;
desktops().forEach(function (d) {
    saved.forEach(function (s) {
        if (s.id !== d.id) return;
        d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
        d.writeConfig("Image", s.image);
        d.writeConfig("FillMode", s.fill);
        d.wallpaperPlugin = s.plugin;
    });
});""")


def _image_file(value):
    """Plasma stores a file URL, a plain path, or a wallpaper package folder."""
    from urllib.parse import unquote
    path = Path(unquote(value.removeprefix("file://")))
    images = path / "contents/images"
    if images.is_dir():
        from orbits.library import _pixel_hint
        files = [p for p in images.iterdir() if p.is_file()]
        return max(files, key=_pixel_hint) if files else None
    return path if path.is_absolute() and path.is_file() else None


def current_wallpaper():
    config = parse(_text(config_home() / "plasma-org.kde.plasma.desktop-appletsrc"))
    for group, values in config.items():
        if group.endswith("][Wallpaper][org.kde.image][General") and values.get("Image"):
            if path := _image_file(values["Image"]):
                return path
    return None


def set_wallpaper(path, options="zoom"):
    if options not in FILL_MODES:
        raise ValueError("Plasma cannot span one image across monitors. Choose another fit.")
    _run(["plasma-apply-wallpaperimage", "--fill-mode", FILL_MODES[options][1], "--", str(Path(path).resolve())])


# ---------------------------------------------------------------- lock screen (never the login screen)
LOCK_IMAGE = "Greeter][Wallpaper][org.kde.image][General"


def lock_wallpaper():
    value = read("kscreenlockerrc", LOCK_IMAGE, "Image")
    return _image_file(value) if value else None


def set_lock_wallpaper(path):
    path = Path(path).resolve()
    if not path.is_file():
        raise RuntimeError("Lock screen image does not exist")
    write("kscreenlockerrc", "Greeter", "WallpaperPlugin", "org.kde.image")
    write("kscreenlockerrc", LOCK_IMAGE, "Image", path.as_uri())
    write("kscreenlockerrc", LOCK_IMAGE, "PreviewImage", path.as_uri())


LOCK_OPTIONS = {  # name: (group, key, default, type)
    "autolock": ("Daemon", "Autolock", "true", "bool"),
    "timeout": ("Daemon", "Timeout", "5", "int"),
    "lock_on_resume": ("Daemon", "LockOnResume", "true", "bool"),
    "grace": ("Daemon", "LockGrace", "5", "int"),
    "always_show_clock": ("Greeter][LnF][General", "alwaysShowClock", "true", "bool"),
    "show_media": ("Greeter][LnF][General", "showMediaControls", "true", "bool"),
}


def lock_options():
    out = {}
    for name, (group, key, default, kind) in LOCK_OPTIONS.items():
        value = read("kscreenlockerrc", group, key, default)
        out[name] = value == "true" if kind == "bool" else int(value) if value.lstrip("-").isdigit() else int(default)
    return out


def set_lock_option(name, value):
    group, key, _default, kind = LOCK_OPTIONS[name]
    if kind == "bool":
        value = "true" if value else "false"
    elif not 0 <= int(value) <= 1440:
        raise ValueError("Value is out of range")
    write("kscreenlockerrc", group, key, value)


# ---------------------------------------------------------------- shared settings interface
class KdeInterface:
    """Plasma's settings behind the GNOME key names shared by themes, fonts, Looks and undo."""
    keys = {"gtk-theme": "s", "icon-theme": "s", "cursor-theme": "s", "cursor-size": "i",
            "font-name": "s", "monospace-font-name": "s"}
    defaults = {"gtk-theme": "Breeze", "icon-theme": "breeze", "cursor-theme": "breeze_cursors",
                "font-name": "Noto Sans 10", "monospace-font-name": "Hack 10"}

    def get_string(self, key):
        if key == "gtk-theme":
            return gtk_theme()
        if key == "icon-theme":
            return read("kdeglobals", "Icons", "Theme", self.defaults[key])
        if key == "cursor-theme":
            return read("kcminputrc", "Mouse", "cursorTheme", self.defaults[key])
        value = read("kdeglobals", "General", "font" if key == "font-name" else "fixed")
        return font_to_pango(value) if value else self.defaults[key]

    def set_string(self, key, value):
        if key == "gtk-theme":
            apply_gtk_theme(value)
        elif key == "icon-theme":
            apply_icon_theme(value)
        elif key == "cursor-theme":
            apply_cursor(value)
        else:
            write("kdeglobals", "General", "font" if key == "font-name" else "fixed", font_from_pango(value))
        return True

    def get_value(self, key):
        from gi.repository import GLib
        if key == "cursor-size":
            size = read("kcminputrc", "Mouse", "cursorSize", "24")
            return GLib.Variant("i", int(size) if size.isdigit() else 24)
        return GLib.Variant("s", self.get_string(key))

    def set_value(self, key, value):
        value = value.unpack()
        if key == "cursor-size":
            apply_cursor(self.get_string("cursor-theme"), value)
        else:
            self.set_string(key, value)
        return True

    def reset(self, key):
        if key == "cursor-size":
            apply_cursor(self.get_string("cursor-theme"), 24)
        else:
            self.set_string(key, self.defaults[key])

    def is_writable(self, key):
        return key in self.keys

    def has_key(self, key):
        return key in self.keys

    def get_property(self, name):
        if name == "settings-schema":
            return self
        raise ValueError(name)

    def connect(self, *args):
        return 0


class KdeBackground:
    def __init__(self):
        self.monitor = None

    def get_string(self, key):
        if key == "picture-options":
            return "zoom"
        path = current_wallpaper()
        return path.as_uri() if path else ""

    def get_property(self, name):
        return self

    def has_key(self, key):
        return key in ("picture-uri", "picture-options")

    def connect(self, signal, callback):
        from gi.repository import Gio
        file = Gio.File.new_for_path(str(config_home() / "plasma-org.kde.plasma.desktop-appletsrc"))
        self.monitor = file.monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
        return self.monitor.connect("changed", lambda *_: callback())


class State:
    """Undo snapshot restored through Plasma's tools; only values that changed are written back."""
    KEYS = ("gtk-theme", "icon-theme", "cursor-theme", "font-name", "monospace-font-name")

    def __init__(self):
        self.interface = KdeInterface()
        self.values = self.read()
        try:
            self.wallpapers = wallpapers()
        except (RuntimeError, ValueError):
            self.wallpapers = None

    def read(self):
        values = {key: self.interface.get_string(key) for key in self.KEYS}
        values["global"] = current_global_theme()
        values["scheme"], values["accent"] = current_color_scheme(), current_accent()
        values["desktop"] = current_desktop_theme()
        values["sounds"] = read("kdeglobals", "Sounds", "Theme", "ocean")
        values["lock"] = {key: read("kscreenlockerrc", LOCK_IMAGE, key) or None for key in ("Image", "PreviewImage")}
        values["lock_options"] = lock_options()
        from orbits.plasma_addons import snapshot
        values["addons"] = snapshot()
        return values

    def restore(self):
        failures = []

        def attempt(changed, function, *args):
            if changed:
                try:
                    function(*args)
                except (RuntimeError, ValueError, OSError) as error:
                    failures.append(str(error))
        old = self.values
        attempt(self.read()["global"] != old["global"], write, "kdeglobals", "KDE", "LookAndFeelPackage", old["global"])
        now = self.read()
        attempt(now["scheme"] != old["scheme"], apply_color_scheme, old["scheme"])
        attempt(now["scheme"] != old["scheme"] or now["accent"] != old["accent"], apply_accent, old["accent"])
        attempt(now["desktop"] != old["desktop"], apply_desktop_theme, old["desktop"])
        for key in self.KEYS:
            attempt(now[key] != old[key], self.interface.set_string, key, old[key])
        attempt(now["sounds"] != old["sounds"], write, "kdeglobals", "Sounds", "Theme", old["sounds"])
        for key, value in old["lock"].items():
            attempt(now["lock"][key] != value, write, "kscreenlockerrc", LOCK_IMAGE, key, value)
        for key, value in old["lock_options"].items():
            attempt(now["lock_options"][key] != value, set_lock_option, key, value)
        from orbits.plasma_addons import restore
        attempt(now["addons"] != old["addons"], restore, old["addons"])
        if self.wallpapers is not None:
            try:
                if wallpapers() != self.wallpapers:
                    restore_wallpapers(self.wallpapers)
            except (RuntimeError, ValueError) as error:
                failures.append(str(error))
        if failures:
            raise RuntimeError("Some Plasma settings could not be restored: " + "; ".join(failures))
