"""What this system supports: drives the System Check window and feature warnings."""
import importlib.util
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path




@dataclass
class Check:
    area: str      # Login Screen, Boot Splash, Themes, Fonts, General
    title: str
    ok: bool
    detail: str = ""
    level: str = ""   # "" (ok/error by ok flag) or "info" for neutral facts
    package: str = ""  # key in dependencies.PACKAGES that would satisfy a failed check


def os_release():
    info = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                info[k] = v.strip().strip('"')
    except OSError:
        pass
    return info


def _gnome_shell_version():
    try:
        out = subprocess.run(["gnome-shell", "--version"], capture_output=True, text=True, timeout=5).stdout
        return out.strip().replace("GNOME Shell ", "")
    except (OSError, subprocess.TimeoutExpired):
        return ""


def usr_read_only():
    try:
        return bool(os.statvfs("/usr").f_flag & os.ST_RDONLY)
    except OSError:
        return False


def _mkinitcpio_hooks():
    hooks = ""
    for path in [Path("/etc/mkinitcpio.conf"), *sorted(Path("/etc/mkinitcpio.conf.d").glob("*.conf"))]:
        try:
            for line in path.read_text().splitlines():
                if line.strip().startswith("HOOKS="):
                    hooks = line
        except OSError:
            pass
    return hooks


def run_checks() -> list[Check]:
    from orbits.dependencies import which
    from orbits.desktop import budgie_wayland, detect
    from orbits.gdm import helper
    from orbits.privileged import POLICY

    rel = os_release()
    checks = [Check("General", "System", True, f"{rel.get('PRETTY_NAME', 'Unknown Linux')}", "info")]
    desktop = detect()
    name = {"gnome": "GNOME", "budgie": "Budgie", "cinnamon": "Cinnamon", "xfce": "Xfce",
            "kde": "KDE Plasma", "niri": "niri", "hyprland": "Hyprland"}.get(desktop)
    checks.append(Check("General", "Desktop session", bool(name), name or "Unknown desktop", "info"))
    if desktop == "gnome":
        shell = _gnome_shell_version()
        checks.append(Check("General", "GNOME Shell", bool(shell), shell or "Version unavailable"))
    if desktop == "kde":
        missing = [t for t in ("plasma-apply-colorscheme", "plasma-apply-wallpaperimage", "plasma-apply-desktoptheme",
                               "plasma-apply-cursortheme", "kwriteconfig6") if not which(t)]
        checks.append(Check("General", "Plasma settings tools", not missing,
                            "Missing: " + ", ".join(missing) if missing else "Available"))
    if desktop in ("niri", "hyprland"):
        from orbits.desktop import wallpaper_daemon
        daemon = wallpaper_daemon()
        checks.append(Check("General", "Wallpaper program", bool(daemon), daemon or
                            "Start swww (or hyprpaper on Hyprland) so Orbits can change the wallpaper"))
    if desktop == "xfce":
        has_xfconf = bool(which("xfconf-query"))
        checks.append(Check("General", "Xfce settings", has_xfconf, "Install xfconf to apply appearance settings"
                            if not has_xfconf else "Wallpaper requires monitor settings initialized in Desktop Settings", package="xfconf"))
    if budgie_wayland():
        checks.append(Check("General", "Budgie wallpaper", True,
                            "Static images only. Spanning and separate dark or lock-screen wallpapers are unavailable.",
                            "info"))
    checks.append(Check("General", "Administrator access (pkexec)", bool(which("pkexec")),
                        "" if which("pkexec") else "Install polkit to make system-wide changes"))
    checks.append(Check("General", "Polkit policy", os.path.exists(POLICY),
                        "Installed — password prompts name Orbits" if os.path.exists(POLICY)
                        else "Not installed (running from source) — prompts mention python3", "info"))
    ro = usr_read_only()
    checks.append(Check("General", "Writable system folders", not ro,
                        "/usr is read-only (immutable system): login screen, boot splash and "
                        "all-users installs are unavailable" if ro else "/usr can be modified"))
    if helper.selinux_enabled():
        checks.append(Check("General", "SELinux", True, "Files Orbits writes are relabelled automatically", "info"))

    # login screen
    from orbits import login
    names = {"gdm": "GDM", "sddm": "SDDM", "plasmalogin": "Plasma Login Manager"}
    installed, running = login.installed(), login.active()
    for manager in installed:
        checks.append(Check("Login Screen", names[manager], True, "Starts with this system" if manager == running
                            else "Installed, but this system starts another login manager", "info"))
    if not installed:
        checks.append(Check("Login Screen", "Login manager", False, "Orbits can customize GDM, SDDM and Plasma "
                                                                    "Login Manager; none is installed"))
    if "gdm" in installed:
        mode, path, name = helper.theme_location()
        if mode == "alternatives":
            detail = f"Managed with update-alternatives ({name}); Orbits adds its own choice and never edits " \
                     "distribution files"
        else:
            detail = f"{path}" + ("" if os.path.exists(path) else " (missing)")
        checks.append(Check("Login Screen", "Theme location", os.path.exists(os.path.realpath(path)), detail))
        tool = which("glib-compile-resources")
        checks.append(Check("Login Screen", "glib-compile-resources", bool(tool),
                            "" if tool else "Needed to build the login theme (glib2 / libglib2.0-bin)", package="glib-tools"))
        checks.append(Check("Login Screen", "dconf", bool(which("dconf")),
                            "" if which("dconf") else "Needed for GDM settings", package="dconf"))

    # boot splash
    ply = bool(which("plymouth-set-default-theme"))
    checks.append(Check("Boot Splash", "Plymouth", ply, "" if ply else "Install plymouth to use boot splashes", package="plymouth"))
    if ply:
        initramfs = next((t for t in ("mkinitcpio", "dracut", "update-initramfs") if which(t)), None)
        checks.append(Check("Boot Splash", "Initramfs tool", bool(initramfs), initramfs or "None found"))
        if initramfs == "mkinitcpio":
            hooked = "plymouth" in _mkinitcpio_hooks()
            checks.append(Check("Boot Splash", "mkinitcpio plymouth hook", hooked,
                                "" if hooked else "Add “plymouth” to HOOKS in /etc/mkinitcpio.conf"))
        try:
            splash = "splash" in Path("/proc/cmdline").read_text().split()
        except OSError:
            splash = False
        checks.append(Check("Boot Splash", "“splash” kernel parameter", splash,
                            "" if splash else "Add “splash” (and “quiet”) to your bootloader's kernel command line"))

    # themes
    from orbits import themes

    ok, enabled, msg = themes.shell_status()
    checks.append(Check("Themes", "User Themes extension", ok and not msg,
                        msg or ("Enabled" if enabled else "Installed — enabled automatically when needed"),
                        "" if desktop == "gnome" else "info"))
    checks.append(Check("Themes", "Flatpak", bool(which("flatpak")),
                        "Can apply app colors to Flatpak apps" if which("flatpak") else "Not installed",
                        "info"))

    # fonts
    checks.append(Check("Fonts", "fontconfig", bool(which("fc-cache")),
                        "" if which("fc-cache") else "Needed to install fonts", package="fontconfig"))

    # downloads and imports
    sandbox = bool(which("bwrap"))
    checks.append(Check("Downloads", "Bubblewrap", sandbox, "Opens downloads in isolation" if sandbox
                        else "Needed to open downloads in isolation", package="bubblewrap"))
    importlib.invalidate_caches()
    for title, ok, detail, package in (
            ("ClamAV", bool(which("clamscan")), "Optional malware scanning", "clamav"),
            ("Minisign", bool(which("minisign")), "Optional verification of trusted publishers", "minisign"),
            ("HEIC images", bool(importlib.util.find_spec("pillow_heif")), "Optional import of HEIC and dynamic wallpapers", "heif")):
        checks.append(Check("Downloads", title, ok, detail, "info" if not ok else "", package))
    return checks


