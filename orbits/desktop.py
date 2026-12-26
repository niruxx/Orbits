"""Desktop settings adapters; session detection never executes shell command text."""
import os
from pathlib import Path
import re
import subprocess


def detect():
    names = os.environ.get("XDG_CURRENT_DESKTOP", "").lower().split(":")
    current = {name.strip().removeprefix("x-") for name in names if name.strip()}
    session = re.split(r"[-_]", os.environ.get("DESKTOP_SESSION", "").lower())
    # A session may advertise GNOME for compatibility, e.g. Budgie:GNOME.
    for desktop in ("budgie", "cinnamon", "xfce"):
        if desktop in current or (desktop in session and (not current or "gnome" in current)):
            return desktop
    if "gnome" in current or (not current and "gnome" in session):
        return "gnome"
    for desktop, names in (("kde", {"kde", "plasma"}), ("niri", {"niri"}), ("hyprland", {"hyprland"})):
        if names & current or (not current and names & set(session)):
            return desktop
    return "unknown"


def budgie_wayland():
    if detect() != "budgie":
        return False
    session_type = os.environ.get("XDG_SESSION_TYPE")
    return session_type == "wayland" if session_type else bool(os.environ.get("WAYLAND_DISPLAY"))


def supports_lock_wallpaper():
    return detect() in ("gnome", "budgie", "kde") and not budgie_wayland()


def supports_slideshows():
    """GNOME slideshow XML is only understood by desktops drawing GNOME-style backgrounds."""
    return detect() not in ("xfce", "kde", "niri", "hyprland") and not budgie_wayland()


def supports_spanned_wallpaper():
    return detect() not in ("kde", "niri", "hyprland") and not budgie_wayland()


def wallpaper_limitation(path, options="zoom"):
    if Path(path).suffix.lower() == ".xml" and not supports_slideshows():
        return "Time-of-day wallpapers are unavailable on this desktop. Choose an image instead."
    if options == "spanned" and not supports_spanned_wallpaper():
        if budgie_wayland():
            return "Budgie on Wayland cannot span a wallpaper across monitors."
        return "This desktop cannot span one wallpaper across monitors."
    return ""


def xfconf(channel, prop, value=None, type_='string'):
    command = ['xfconf-query','-c',channel,'-p',prop]
    if value is not None:
        existing = subprocess.run(command, capture_output=True, text=True)
        if existing.returncode:
            command += ['--create','--type',type_]
        command += ['--set',str(value)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Could not update XFCE settings')
    return result.stdout.strip()


def xfconf_properties(channel):
    result = subprocess.run(["xfconf-query", "-c", channel, "-l"],
                            capture_output=True, text=True, check=True)
    return [line for line in result.stdout.splitlines() if line.startswith("/")]


def reset_xfconf(channel, prop):
    result = subprocess.run(["xfconf-query", "-c", channel, "-p", prop, "--reset"],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Could not reset Xfce settings")


class XfceInterface:
    keys = {
        "gtk-theme": ("/Net/ThemeName", "s", "Adwaita"),
        "icon-theme": ("/Net/IconThemeName", "s", "Adwaita"),
        "cursor-theme": ("/Gtk/CursorThemeName", "s", ""),
        "cursor-size": ("/Gtk/CursorThemeSize", "i", "0"),
        "font-name": ("/Gtk/FontName", "s", "Sans 10"),
        "document-font-name": ("/Gtk/FontName", "s", "Sans 10"),
        "monospace-font-name": ("/Gtk/MonospaceFontName", "s", "Monospace 10"),
        "text-scaling-factor": ("/Xft/DPI", "i", "-1"),
    }

    def get_string(self, key):
        prop, _, default = self.keys[key]
        try:
            return xfconf("xsettings", prop)
        except RuntimeError:
            if prop in xfconf_properties("xsettings"):
                raise
            return default

    def set_string(self, key, value):
        xfconf('xsettings',self.keys[key][0],value)
        return True

    def get_value(self, key):
        from gi.repository import GLib
        value = self.get_string(key)
        if key == 'text-scaling-factor':
            dpi = int(value)
            return GLib.Variant('d',dpi/96 if dpi>0 else 1.0)
        return GLib.Variant(self.keys[key][1], int(value) if self.keys[key][1]=='i' else value)

    def set_value(self, key, value):
        value = value.unpack()
        if key == 'text-scaling-factor':
            value = round(value*96)
        xfconf('xsettings',self.keys[key][0],value,'int' if self.keys[key][1]=='i' else 'string')
        return True

    def connect(self, *args):
        # xfconf changes are picked up on the next refresh; this adapter owns no daemon.
        return 0

    def bind(self, key, widget, prop, flags):
        from gi.repository import GLib
        widget.set_property(prop, self.get_value(key).unpack())
        return widget.connect('notify::'+prop, lambda obj, _param:self.set_value(
            key, GLib.Variant('d' if key=='text-scaling-factor' else self.keys[key][1], obj.get_property(prop))))

    def get_property(self, name):
        if name == 'settings-schema':
            return self
        raise ValueError(name)

    def has_key(self, key):
        return key in self.keys

    def reset(self, key):
        reset_xfconf("xsettings", self.keys[key][0])


class SettingsUnion:
    """Use a desktop's native keys and fall back only for keys it does not define."""
    def __init__(self, primary, fallback):
        self.primary, self.fallback = primary, fallback

    def target(self, key):
        for settings in (self.primary, self.fallback):
            if settings.get_property('settings-schema').has_key(key):
                return settings
        raise ValueError(f'This desktop does not support {key}')

    def has_key(self, key):
        return any(settings.get_property('settings-schema').has_key(key) for settings in (self.primary,self.fallback))

    def get_property(self, name):
        return self if name=='settings-schema' else self.primary.get_property(name)

    def get_key(self, key):
        return self.target(key).get_property('settings-schema').get_key(key)

    def get_string(self, key):return self.target(key).get_string(key)
    def set_string(self, key, value):return self.target(key).set_string(key,value)
    def get_value(self, key):return self.target(key).get_value(key)
    def set_value(self, key, value):return self.target(key).set_value(key,value)
    def get_double(self, key):return self.get_value(key).unpack()
    def set_double(self, key, value):
        from gi.repository import GLib
        return self.set_value(key, GLib.Variant('d',value))
    def connect(self, signal, callback):
        key = signal.partition("::")[2]
        return (self.target(key) if key else self.primary).connect(signal, callback)
    def bind(self, key, widget, prop, flags):
        return self.target(key).bind(key,widget,prop,flags)

    def is_writable(self, key):
        return self.target(key).is_writable(key)

    def reset(self, key):
        self.target(key).reset(key)


class XfceBackground:
    def get_string(self,key):
        if key=='picture-options':return 'zoom'
        prop=next((p for p in xfconf_properties("xfce4-desktop")
                   if p.startswith('/backdrop/') and p.endswith('/last-image')),None)
        path=xfconf('xfce4-desktop',prop) if prop else ''
        return Path(path).as_uri() if path and Path(path).is_absolute() else ''
    def get_property(self,name):return self
    def has_key(self,key):return key in ('picture-uri','picture-options')
    def connect(self,*args):return 0


def interface_settings():
    from gi.repository import Gio
    desktop = detect()
    if desktop == 'xfce':return XfceInterface()
    base=Gio.Settings.new('org.gnome.desktop.interface')
    if desktop == "kde":
        from orbits.kde import KdeInterface
        return SettingsUnion(KdeInterface(), base)
    if desktop=='cinnamon':return SettingsUnion(Gio.Settings.new('org.cinnamon.desktop.interface'),base)
    return base


def background_settings():
    from gi.repository import Gio
    desktop = detect()
    if desktop == "xfce":
        return XfceBackground()
    if desktop == "kde":
        from orbits.kde import KdeBackground
        return KdeBackground()
    if desktop == "cinnamon":
        return Gio.Settings.new("org.cinnamon.desktop.background")
    return Gio.Settings.new("org.gnome.desktop.background")


def set_wallpaper(light, dark=None, options="zoom"):
    from gi.repository import GLib

    if reason := wallpaper_limitation(light, options):
        raise ValueError(reason)
    if detect() == "xfce":
        xfce_wallpaper(light, options)
        return
    if detect() == "kde":
        from orbits import kde
        kde.set_wallpaper(light, options)
        return
    bg = background_settings()
    light_uri = GLib.filename_to_uri(light)
    values = {"picture-options": options, "picture-uri": light_uri}
    if not budgie_wayland() and bg.get_property("settings-schema").has_key("picture-uri-dark"):
        values["picture-uri-dark"] = GLib.filename_to_uri(dark) if dark else light_uri
    bg.delay()
    for key, value in values.items():
        if not bg.set_string(key, value):
            bg.revert()
            raise RuntimeError(f"Could not set wallpaper setting “{key}”.")
    bg.apply()
    if detect() in ("niri", "hyprland"):
        compositor_wallpaper(light)


def wallpaper_daemon():
    """The running wallpaper program on compositors that do not draw backgrounds themselves."""
    import shutil
    for name in ("awww", "swww"):
        if shutil.which(name) and subprocess.run([name, "query"], capture_output=True, timeout=5).returncode == 0:
            return name
    if shutil.which("hyprctl") and shutil.which("hyprpaper") and \
            subprocess.run(["pgrep", "-x", "hyprpaper"], capture_output=True).returncode == 0:
        return "hyprpaper"
    return None


def compositor_wallpaper(path):
    path = str(Path(path).resolve())
    daemon = wallpaper_daemon()
    if daemon in ("awww", "swww"):
        command = [daemon, "img", "--", path]
    elif daemon == "hyprpaper":
        if "," in path or "\n" in path:
            raise ValueError("hyprpaper cannot load a path containing a comma")
        command = ["hyprctl", "hyprpaper", "reload", "," + path]
    else:
        return  # Shells that follow the GNOME background keys have already been told.
    result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"{daemon} could not set the wallpaper")


def set_lock_wallpaper(path):
    if not supports_lock_wallpaper():
        raise RuntimeError("Separate lock-screen wallpapers are unavailable on this desktop.")
    if detect() == "kde":
        from orbits import kde
        kde.set_lock_wallpaper(path)
        return
    from gi.repository import Gio, GLib
    lock = Gio.Settings.new("org.gnome.desktop.screensaver")
    lock.set_string("picture-options", "zoom")
    lock.set_string("picture-uri", GLib.filename_to_uri(str(path)))


def lock_wallpaper():
    """Path of the lock-screen image, or None."""
    if not supports_lock_wallpaper():
        return None
    if detect() == "kde":
        from orbits import kde
        path = kde.lock_wallpaper()
        return str(path) if path else None
    from gi.repository import Gio, GLib
    uri = Gio.Settings.new("org.gnome.desktop.screensaver").get_string("picture-uri")
    try:
        return GLib.filename_from_uri(uri)[0] if uri else None
    except GLib.Error:
        return None


def xfce_wallpaper(path, options='zoom'):
    props = [p for p in xfconf_properties("xfce4-desktop")
             if p.startswith('/backdrop/') and p.endswith('/last-image')]
    if not props:
        raise RuntimeError('XFCE has no configured monitor backgrounds; open Desktop Settings first')
    previous = {p:xfconf('xfce4-desktop',p) for p in props}
    styles = {p.rsplit('/',1)[0]+'/image-style':None for p in props}
    for prop in styles:
        styles[prop] = xfconf('xfce4-desktop',prop)
    try:
        for prop in props:
            xfconf('xfce4-desktop',prop,str(Path(path).resolve()))
        for prop in styles:
            xfconf('xfce4-desktop',prop,{'none':0,'centered':1,'wallpaper':2,'stretched':3,'scaled':4,'zoom':5,'spanned':6}.get(options,5),'int')
    except Exception:
        for prop, value in previous.items():
            xfconf('xfce4-desktop',prop,value)
        for prop, value in styles.items():
            xfconf('xfce4-desktop',prop,value,'int')
        raise
    return previous, styles
