"""Login screens. Each display manager has its own backend; none shares settings with the lock screen.

A backend offers: values, tabs(), set(), write_spec(), save_choices(), reset(), preview() and limitations().
GDM keeps its original implementation in orbits.gdm; orbits.login.gdm presents it through the same interface.
"""
import os
from pathlib import Path
import shutil

NAMES = {"gdm": "GDM", "sddm": "SDDM", "plasmalogin": "Plasma Login Manager", "lightdm": "LightDM", "greetd": "greetd",
         "ly": "Ly", "lxdm": "LXDM"}
SUPPORTED = ("plasmalogin", "sddm", "gdm")
UNIT = Path("/etc/systemd/system/display-manager.service")


def active():
    """The display manager systemd starts at boot, or ""."""
    try:
        name = Path(os.readlink(UNIT)).name.removesuffix(".service")
    except OSError:
        try:  # Debian also records the choice here
            name = Path(Path("/etc/X11/default-display-manager").read_text().strip()).name
        except OSError:
            return ""
    return "gdm" if name == "gdm3" else name


def installed():
    commands = {"gdm": ("gdm", "gdm3", "/usr/sbin/gdm3"), "sddm": ("sddm",), "plasmalogin": ("plasmalogin",)}
    return [name for name in SUPPORTED if any(shutil.which(c) or os.access(c, os.X_OK) for c in commands[name])]


def available():
    """Supported login managers on this system, the active one first."""
    current = active()
    return sorted(installed(), key=lambda name: name != current)


def sessions():
    out = {}
    for base in ("/usr/local/share/wayland-sessions", "/usr/share/wayland-sessions",
                 "/usr/local/share/xsessions", "/usr/share/xsessions"):
        for path in sorted(Path(base).glob("*.desktop")) if os.path.isdir(base) else []:
            title = path.stem
            try:
                for line in path.read_text(errors="replace").splitlines():
                    if line.startswith("Name="):
                        title = line[5:].strip() or title
                        break
            except OSError:
                continue
            out.setdefault(path.name, title + (" (X11)" if "xsessions" in base else ""))
    return out


def backend(name):
    if name == "sddm":
        from orbits.login.sddm import SddmLogin
        return SddmLogin()
    if name == "plasmalogin":
        from orbits.login.plasma import PlasmaLogin
        return PlasmaLogin()
    if name == "gdm":
        from orbits.login.gdm import GdmLogin
        return GdmLogin()
    raise ValueError(f"Unsupported login manager: {name}")
