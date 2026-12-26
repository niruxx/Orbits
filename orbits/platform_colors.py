"""App Colors for Plasma and for Qt apps outside Plasma, each applied and removed on its own.

GTK and libadwaita colors stay in orbits.colors.
"""
import configparser
import hashlib
import os
import re
import shutil
import tempfile

from orbits import kde
from orbits.config import CONFIG_DIR, JsonStore
from orbits.palettes import rgb
from orbits.undo import FilesState, reversible

PREFIX = "Orbits-"


def _store():
    return JsonStore(CONFIG_DIR / "platform-colors.json")


def _schemes():
    return kde.data_home() / "color-schemes"


def _undo(*paths):
    return FilesState([*paths, CONFIG_DIR / "platform-colors.json"])


# ---------------------------------------------------------------- Plasma
def plasma_supported():
    from orbits.desktop import detect
    return detect() == "kde" and bool(shutil.which("plasma-apply-colorscheme"))


def plasma_applied():
    return plasma_supported() and kde.current_color_scheme().startswith(PREFIX)


def _clean(keep=""):
    for path in _schemes().glob(PREFIX + "*.colors"):
        if path.stem != keep and re.fullmatch(PREFIX + r"[0-9a-f]{12}", path.stem) and not path.is_symlink():
            path.unlink(missing_ok=True)


@reversible("Plasma colors applied", extra=lambda *_: _undo(*_schemes().glob(PREFIX + "*.colors")))
def apply_plasma(variant):
    """Plasma ignores a request for the scheme name already in use, so the name follows the colors."""
    digest = hashlib.sha256(repr(sorted(variant.items())).encode()).hexdigest()[:12]
    name = PREFIX + digest
    store, current = _store(), kde.current_color_scheme()
    if not current.startswith(PREFIX):
        store.data["plasma"] = {"scheme": current, "accent": kde.current_accent()}
        store.save()
    _schemes().mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=_schemes(), delete=False) as stream:
        stream.write(kde.scheme_text(kde.palette_scheme(variant, "Orbits"), name))
    os.chmod(stream.name, 0o644)
    os.replace(stream.name, _schemes() / f"{name}.colors")
    kde.apply_color_scheme(name)
    # The scheme carries the accent; a separate accent would override it.
    if kde.current_accent():
        kde.apply_accent("")
    _clean(name)


@reversible("Plasma colors restored", extra=lambda *_: _undo(*_schemes().glob(PREFIX + "*.colors")))
def remove_plasma():
    if not plasma_applied():
        return
    store = _store()
    previous = store.data.get("plasma") or {}
    scheme = previous.get("scheme", "")
    if scheme not in kde.color_schemes():
        scheme = "BreezeLight"
    kde.apply_color_scheme(scheme, previous.get("accent") or None)
    store.data.pop("plasma", None)
    store.save()
    _clean()


# ---------------------------------------------------------------- Qt apps through qt6ct
def _qt6ct():
    return kde.config_home() / "qt6ct"


def qt_supported():
    """qt6ct is ignored inside Plasma, where the color scheme already reaches Qt apps."""
    from orbits.desktop import detect
    return detect() != "kde" and bool(shutil.which("qt6ct"))


def _read_config():
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    config.read(_qt6ct() / "qt6ct.conf")
    if not config.has_section("Appearance"):
        config.add_section("Appearance")
    return config


def _write_config(config):
    folder = _qt6ct()
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=folder, delete=False) as stream:
        config.write(stream, space_around_delimiters=False)
    os.replace(stream.name, folder / "qt6ct.conf")


def qt_applied():
    return qt_supported() and _read_config().get("Appearance", "color_scheme_path", fallback="").endswith("/Orbits.conf")


def qt_palette(variant):
    """QPalette roles in the order qt6ct stores them."""
    p = {k: tuple(round(v * 255) for v in rgb(value)) for k, value in variant.items()}

    def mix(a, b, t):
        return tuple(round(x + (y - x) * t) for x, y in zip(a, b))
    fg, window, base, button, accent = p["window_fg"], p["window_bg"], p["view_bg"], p["card_bg"], p["accent"]
    on_accent = (0, 0, 0) if sum(v * w for v, w in zip(accent, (0.299, 0.587, 0.114))) > 140 else (255, 255, 255)
    white, black = (255, 255, 255), (0, 0, 0)

    def roles(text):
        return [text, button, mix(button, white, .3), mix(button, white, .15), mix(button, black, .4), mix(button, black, .2), text, white, text,
                base, window, black, accent, on_accent, accent, mix(accent, fg, .35), mix(base, fg, .05), window, p["popover_bg"], fg,
                mix(fg, base, .45), accent]
    line = lambda text: ", ".join("#ff%02x%02x%02x" % c for c in roles(text))
    return f"[ColorScheme]\nactive_colors={line(fg)}\ndisabled_colors={line(mix(fg, window, .5))}\ninactive_colors={line(fg)}\n"


@reversible("Qt colors applied", extra=lambda *_: _undo(_qt6ct() / "qt6ct.conf", _qt6ct() / "colors/Orbits.conf"))
def apply_qt(variant):
    config, store = _read_config(), _store()
    path = _qt6ct() / "colors/Orbits.conf"
    section = config["Appearance"]
    if section.get("color_scheme_path") != str(path):
        store.data["qt"] = {k: section.get(k) for k in ("color_scheme_path", "custom_palette")}
        store.save()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(qt_palette(variant))
    section["color_scheme_path"], section["custom_palette"] = str(path), "true"
    _write_config(config)


@reversible("Qt colors restored", extra=lambda *_: _undo(_qt6ct() / "qt6ct.conf", _qt6ct() / "colors/Orbits.conf"))
def remove_qt():
    if not qt_applied():
        return
    config, store = _read_config(), _store()
    previous = store.data.pop("qt", None) or {}
    for key in ("color_scheme_path", "custom_palette"):
        if previous.get(key) is None:
            config.remove_option("Appearance", key)
        else:
            config["Appearance"][key] = previous[key]
    _write_config(config)
    store.save()
    (_qt6ct() / "colors/Orbits.conf").unlink(missing_ok=True)
