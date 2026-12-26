"""KWin and Plasma add-ons: window decorations, effects, scripts, switchers, splash screens, widgets.

Decorations are artwork. Everything else is a KPackage containing QML or JavaScript that runs in the
user's session, so installing one always needs explicit consent (see ThemeManager.install) and nothing
here ever runs a file from a package: Plasma itself loads it once the user turns it on.
"""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re

from orbits import kde

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,100}$")
AURORAE = "__aurorae__svg__"
DECORATION = "org.kde.kdecoration2"
NATIVE_DECORATIONS = {"Breeze": ("org.kde.breeze", "Breeze"), "Oxygen": ("org.kde.oxygen", "Oxygen")}
STRUCTURES = {"kwin-effects": "KWin/Effect", "kwin-scripts": "KWin/Script", "kwin-switchers": "KWin/WindowSwitcher",
              "plasma-splash": "Plasma/LookAndFeel", "plasma-global": "Plasma/LookAndFeel",
              "plasma-widgets": "Plasma/Applet", "plasma-wallpapers": "Plasma/Wallpaper"}


@dataclass(frozen=True)
class Info:
    """What a package says about itself."""
    id: str
    name: str
    description: str = ""
    category: str = ""
    version: str = ""
    structure: str = ""
    default_on: bool = False
    exclusive: str = ""   # effects in one exclusive category replace each other
    internal: bool = False


# ---------------------------------------------------------------- package metadata
def read_info(path):
    """Info from a package folder or a built-in effect's JSON file, or None."""
    path = Path(path)
    source = path / "metadata.json" if path.is_dir() else path
    try:
        if source.is_symlink() and path.is_dir() or source.stat().st_size > 1024**2:
            return None
        data = json.loads(source.read_text(encoding="utf-8"))
        plugin = data["KPlugin"]
        effect = data.get("org.kde.kwin.effect") or {}
        services = plugin.get("ServiceTypes") or []

        def text(key, limit=200):
            value = plugin.get(key, "")
            return "".join(c for c in str(value) if c.isprintable())[:limit]
        identifier = text("Id") or (path.name if path.is_dir() else path.stem)
        return Info(identifier, text("Name") or identifier, text("Description", 400), text("Category"), text("Version", 40),
                    str(data.get("KPackageStructure") or (services[0] if services else "")), plugin.get("EnabledByDefault") is True,
                    str(effect.get("exclusiveGroup") or data.get("X-KWin-Exclusive-Category") or ""),
                    effect.get("internal") is True or str(data.get("X-KWin-Internal")).lower() == "true")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return None


def is_package(kind, path):
    """Whether a folder is a usable package of this kind."""
    info = read_info(path)
    if info is None or not ID_RE.fullmatch(info.id) or info.structure != STRUCTURES[kind]:
        return False
    contents = Path(path) / "contents"
    if kind == "plasma-splash":
        return (contents / "splash/Splash.qml").is_file()
    if kind == "plasma-global":
        return (contents / "defaults").is_file()
    return contents.is_dir()


def outdated(root):
    """True when an archive only holds Plasma 5 packages, so the message can say why nothing was found."""
    root = Path(root)
    return any(root.rglob("metadata.desktop")) and not any(root.rglob("metadata.json"))


def is_decoration(path):
    path = Path(path)
    return any((path / f"decoration.{suffix}").is_file() for suffix in ("svg", "svgz"))


def preview(path):
    contents = Path(path) / "contents"
    for name in ("previews/preview.png", "previews/splash.png", "previews/fullscreenpreview.jpg", "screenshot.png", "screenshot.jpg"):
        if (contents / name).is_file():
            return contents / name
    return None


# ---------------------------------------------------------------- KWin
def _call(path, interface, method, arguments=None, reply=None):
    from gi.repository import Gio, GLib
    try:
        result = Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
            "org.kde.KWin", path, interface, method, arguments, GLib.VariantType(reply) if reply else None,
            Gio.DBusCallFlags.NO_AUTO_START, 5000, None)
    except GLib.Error as error:
        raise RuntimeError("KWin is not responding") from error
    return result.unpack()


def reconfigure():
    try:
        _call("/KWin", "org.kde.KWin", "reconfigure")
    except RuntimeError:
        pass  # the configuration is read when KWin starts


def _enabled(info):
    value = kde.read("kwinrc", "Plugins", info.id + "Enabled")
    return value.lower() == "true" if value else info.default_on


def builtin_effects():
    """Effects compiled into KWin, without the internal ones that System Settings hides too."""
    found = {}
    for base in kde.data_dirs():
        for folder in ("kwin", "kwin-wayland"):
            for path in sorted((base / folder / "builtin-effects").glob("*.json")):
                info = read_info(path)
                if info and not info.internal and ID_RE.fullmatch(info.id):
                    found.setdefault(path.stem, Info(**{**info.__dict__, "id": path.stem}))
    return found


def packages(kind, directories):
    found = {}
    for base in directories:
        try:
            folders = sorted(p for p in Path(base).iterdir() if p.is_dir())
        except OSError:
            continue
        for path in folders:
            if path.name not in found and is_package(kind, path):
                found[path.name] = (read_info(path), path)
    return found


def _switchable(kind, directories):
    out = {name: info for name, (info, _path) in packages(kind, directories).items() if not info.internal}
    if kind == "kwin-effects":
        out = {**builtin_effects(), **out}
    return out


def enabled(kind, directories):
    return {name for name, info in _switchable(kind, directories).items() if _enabled(info)}


def _switch(kind, name, on):
    kde.write("kwinrc", "Plugins", name + "Enabled", "true" if on else "false")
    if kind == "kwin-effects":
        # KWin may have acted on the configuration already, so ask for the outcome instead of trusting the reply.
        _call("/Effects", "org.kde.kwin.Effects", "loadEffect" if on else "unloadEffect", _text(name))
        return _call("/Effects", "org.kde.kwin.Effects", "isEffectLoaded", _text(name), "(b)") if on else (True,)
    if not on:
        _call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", _text(name), "(b)")
    _call("/Scripting", "org.kde.kwin.Scripting", "start")
    return (True,)


def _text(value):
    from gi.repository import GLib
    return GLib.Variant("(s)", (value,))


def set_enabled(kind, name, on, directories):
    """Turn an effect or script on or off now and for later sessions. Returns the names it replaced."""
    known = _switchable(kind, directories)
    if name not in known:
        raise RuntimeError("This add-on is not installed")
    info, replaced = known[name], []
    if on and info.exclusive:
        replaced = [other for other, i in known.items() if other != name and i.exclusive == info.exclusive and _enabled(i)]
    for other in replaced:
        _switch(kind, other, False)
    result = _switch(kind, name, on)
    if on and result and result[0] is False:
        kde.write("kwinrc", "Plugins", name + "Enabled", "false")
        for other in replaced:
            _switch(kind, other, True)
        raise RuntimeError(f"KWin could not load “{info.name}”. It may need a different Plasma version or graphics feature.")
    return replaced


# ---------------------------------------------------------------- one-of-many choices
def current_decoration():
    theme = kde.read("kwinrc", DECORATION, "theme", "Breeze")
    return theme.removeprefix(AURORAE)


def aurorae_library():
    """KWin 6.3 moved SVG decorations into their own plugin."""
    for base in ("/usr/lib/qt6/plugins", "/usr/lib64/qt6/plugins", *(str(p) for p in Path("/usr/lib").glob("*/qt6/plugins"))):
        if os.path.exists(f"{base}/org.kde.kdecoration3/org.kde.kwin.aurorae.v2.so"):
            return "org.kde.kwin.aurorae.v2"
    return "org.kde.kwin.aurorae"


def apply_decoration(name, directories):
    if name in NATIVE_DECORATIONS:
        library, theme = NATIVE_DECORATIONS[name]
    elif any(is_decoration(Path(base) / name) for base in directories):
        library, theme = aurorae_library(), AURORAE + name
    else:
        raise RuntimeError("Window decoration is not installed")
    _write_decoration(library, theme)


def _write_decoration(library, theme):
    kde.write("kwinrc", DECORATION, "library", library)
    kde.write("kwinrc", DECORATION, "theme", theme)
    reconfigure()


def current_switcher():
    return kde.read("kwinrc", "TabBox", "LayoutName", "thumbnail_grid")


def current_splash():
    return kde.read("ksplashrc", "KSplash", "Theme", "org.kde.breeze.desktop")


def current_wallpaper_plugins():
    groups = kde.parse(kde._text(kde.config_home() / "plasma-org.kde.plasma.desktop-appletsrc"))
    return {v["wallpaperplugin"] for g, v in groups.items() if g.startswith("Containments][") and v.get("wallpaperplugin")
            and v.get("activityId")}


def apply(kind, name, directories):
    if kind == "plasma-decorations":
        apply_decoration(name, directories)
        return
    if name not in packages(kind, directories):
        raise RuntimeError("This add-on is not installed")
    if kind == "kwin-switchers":
        kde.write("kwinrc", "TabBox", "LayoutName", name)
        reconfigure()
    elif kind == "plasma-splash":
        kde.write("ksplashrc", "KSplash", "Engine", "KSplashQML")
        kde.write("ksplashrc", "KSplash", "Theme", name)
    elif kind == "plasma-global":
        kde._apply_global_theme(name)
    elif kind == "plasma-wallpapers":
        kde._script("var id = " + json.dumps(name) + "; desktops().forEach(function (d) { d.wallpaperPlugin = id; });")
    else:
        raise ValueError(kind)


def add_widget(name, panel, directories):
    """Place a widget on the first panel or desktop; undoing removes exactly that widget."""
    from orbits.undo import publish
    if name not in packages("plasma-widgets", directories):
        raise RuntimeError("Widget is not installed")
    place = "panels()" if panel else "desktops()"
    reply = kde._script("var where = " + place + "[0]; if (where) { var w = where.addWidget(" + json.dumps(name)
                        + "); if (w) print(where.id + ' ' + w.id); }")
    try:
        container, widget = (int(v) for v in reply.split())
    except ValueError:
        raise RuntimeError("Plasma could not add this widget. It may need another Plasma version.") from None
    find = "panelById" if panel else "desktopById"
    publish("Widget added", lambda: kde._script(f"var w = {find}({container}).widgetById({widget}); if (w) w.remove();") and None)


# ---------------------------------------------------------------- undo
def snapshot():
    return {"plugins": _plugins(), "library": kde.read("kwinrc", DECORATION, "library", "org.kde.breeze"),
            "decoration": kde.read("kwinrc", DECORATION, "theme", "Breeze"), "switcher": current_switcher(), "splash": current_splash()}


def _plugins():
    out = {}
    for path in kde._layers("kwinrc"):
        out.update(kde.parse(kde._text(path)).get("Plugins", {}))
    return {k: v for k, v in out.items() if k.endswith("Enabled")}


def restore(old):
    now = snapshot()
    if (now["library"], now["decoration"]) != (old["library"], old["decoration"]):
        _write_decoration(old["library"], old["decoration"])
    if now["switcher"] != old["switcher"]:
        kde.write("kwinrc", "TabBox", "LayoutName", old["switcher"])
        reconfigure()
    if now["splash"] != old["splash"]:
        kde.write("ksplashrc", "KSplash", "Theme", old["splash"])
    changed = [k for k in {**now["plugins"], **old["plugins"]} if now["plugins"].get(k) != old["plugins"].get(k)]
    scripts, effects = False, builtin_effects()
    for key in sorted(changed, key=lambda k: old["plugins"].get(k) == "true"):  # turn off first: some replace each other
        kde.write("kwinrc", "Plugins", key, old["plugins"].get(key))
        name = key.removesuffix("Enabled")
        value = old["plugins"].get(key)
        on = value == "true" if value is not None else name in effects and effects[name].default_on or _default_on(name)
        try:
            _call("/Effects", "org.kde.kwin.Effects", "loadEffect" if on else "unloadEffect", _text(name))
            if not on:
                _call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", _text(name))
            scripts = True
        except RuntimeError:
            pass
    if scripts:
        _call("/Scripting", "org.kde.kwin.Scripting", "start")


def _default_on(name):
    for base in kde.data_dirs():
        for folder in ("kwin/effects", "kwin/scripts"):
            info = read_info(base / folder / name)
            if info:
                return info.default_on
    return False
