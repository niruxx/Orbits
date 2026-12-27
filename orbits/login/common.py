"""Shared plumbing for the SDDM and Plasma Login Manager editors."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from orbits.config import CACHE_DIR, CONFIG_DIR, JsonStore

EXPORT_DIR = CACHE_DIR / "login"

# Orbits' own choices: the source image and effects are not recoverable from the rendered background.
BACKGROUND_DEFAULTS = {"bg_mode": "default", "bg_image": "", "bg_blur": 0, "bg_dim": 0, "bg_monitors": [],
                       "bg_color": "#1e1e2e", "bg_color2": "#5b3a8e", "bg_gradient": "vertical"}


def row(key, kind, label, subtitle="", **extra):
    return {"key": key, "type": kind, "label": label, "subtitle": subtitle, **extra}


def section(title, *rows, subtitle=""):
    return {"title": title, "subtitle": subtitle, "rows": [r for r in rows if r]}


def choices(values):
    return [{"value": v, "label": label} for v, label in (values.items() if isinstance(values, dict) else values)]


def user_choices(first):
    from orbits.gdm.model import login_users
    return choices([("", first), *((name, f"{full} ({name})" if full != name else name) for name, full in login_users())])


def session_choices(first):
    from orbits.login import sessions
    return choices([("", first), *sessions().items()])


def ini(path):
    from orbits.kde import parse
    try:
        return parse(Path(path).read_text(errors="replace"))
    except OSError:
        return {}


def merged(paths):
    """Later files win."""
    out = {}
    for path in paths:
        for group, values in ini(path).items():
            out.setdefault(group, {}).update(values)
    return out


class LoginBackend:
    id = ""
    defaults = {}
    native_color = False  # the greeter draws solid colors itself

    def __init__(self):
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)
        self.store = JsonStore(CONFIG_DIR / f"login-{self.id}.json", BACKGROUND_DEFAULTS)
        self.values = {**self.defaults, **self.store.data}
        self.read_system()

    def set(self, key, value):
        if key not in self.values:
            raise KeyError(key)
        if key.startswith("autologin") or key not in BACKGROUND_DEFAULTS:
            self.values[key] = value
            return
        self.values[key] = value
        self.store.data[key] = value

    def save_choices(self):
        """Persist what cannot be read back from the system; called after a successful apply."""
        self.store.save()

    def render_background(self):
        """Render the chosen background to a file, or None to leave it to the greeter. Runs in a worker thread."""
        from orbits.gdm.backgrounds import render_backgrounds, render_gradient
        if self.values["bg_mode"] == "gradient" or (self.values["bg_mode"] == "color" and not self.native_color):
            v = self.values
            end = v["bg_color2"] if v["bg_mode"] == "gradient" else v["bg_color"]
            return render_gradient(v["bg_color"], end, v["bg_gradient"] == "horizontal", EXPORT_DIR / self.id)
        if self.values["bg_mode"] != "image":
            return None
        return render_backgrounds(self.values, EXPORT_DIR / self.id)["dark"]

    def write_spec(self):
        spec = self.build_spec(self.render_background())
        path = EXPORT_DIR / f"{self.id}.json"
        with tempfile.NamedTemporaryFile("w", dir=EXPORT_DIR, delete=False) as stream:
            json.dump(spec, stream, indent=2)
        os.chmod(stream.name, 0o600)
        os.replace(stream.name, path)
        return path

    def reset(self):
        for key, value in BACKGROUND_DEFAULTS.items():
            self.store.data[key] = value
        self.store.save()
        self.values = {**self.defaults, **self.store.data}
        self.read_system()

    @staticmethod
    def background_rows(per_monitor=True):
        modes = [("default", "Unchanged"), ("image", "Image"), ("color", "Solid color"), ("gradient", "Gradient")]
        image = {"bg_mode": ["image"]}
        return [row("bg_mode", "choice", "Background", choices=choices(modes)),
                row("bg_image", "image", "Image", "Copied to a system folder when applied", when=image),
                row("bg_monitors", "monitors", "Per-monitor images", "Leave a monitor empty to use the main image",
                    when=image) if per_monitor else None,
                row("bg_blur", "slider", "Blur", min=0, max=100, unit="px", when=image),
                row("bg_dim", "slider", "Dim", min=0, max=90, unit="%", when=image),
                row("bg_color", "color", "Color", when={"bg_mode": ["color", "gradient"]}),
                row("bg_color2", "color", "Second color", when={"bg_mode": ["gradient"]}),
                row("bg_gradient", "choice", "Direction", choices=choices({"vertical": "Vertical", "horizontal": "Horizontal"}),
                    when={"bg_mode": ["gradient"]})]


def sandboxed_preview(command, *, overlays=()):
    """Start a greeter's test mode without network access or a view of the user's files.

    overlays: (source, destination) read-only files placed over the system's.
    """
    import shutil
    if not shutil.which("bwrap"):
        raise RuntimeError("Install bubblewrap to preview login themes safely")
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    display = os.environ.get("WAYLAND_DISPLAY", "")
    # Replaced by empty folders. The home folder is not always below /home.
    private = [Path("/tmp"), Path("/home"), Path("/root"), Path("/run/user"), Path.home()]
    argv = ["bwrap", "--ro-bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc",
            *(part for folder in private for part in ("--tmpfs", str(folder))), "--unshare-net", "--unshare-pid", "--unshare-ipc", "--die-with-parent", "--new-session"]
    if runtime and display:
        socket = display if display.startswith("/") else os.path.join(runtime, display)
        argv += ["--dir", runtime, "--bind", socket, socket]
    if os.environ.get("DISPLAY") and os.path.isdir("/tmp/.X11-unix"):
        argv += ["--ro-bind", "/tmp/.X11-unix", "/tmp/.X11-unix"]
        authority = os.environ.get("XAUTHORITY", "")
        if authority and os.path.isfile(authority):
            argv += ["--ro-bind", authority, authority]
    rebuilt = set()
    for source, destination in overlays:
        parent = os.path.dirname(destination)
        hidden = any(Path(destination).is_relative_to(folder) for folder in private)
        if not hidden and not os.path.exists(destination) and parent not in rebuilt:
            # The mount point is missing on a read-only tree: rebuild its folder entry by entry.
            rebuilt.add(parent)
            argv += ["--tmpfs", parent]
            for entry in os.scandir(parent):
                if entry.is_symlink():
                    argv += ["--symlink", os.readlink(entry.path), entry.path]
                else:
                    argv += ["--ro-bind-try", entry.path, entry.path]
        argv += ["--ro-bind", str(source), destination]
    argv += ["--unsetenv", "DBUS_SESSION_BUS_ADDRESS", "--chdir", "/", "--", *command]
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
