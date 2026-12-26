"""Login Screen editor for GDM, SDDM and Plasma Login Manager, and the separate Lock Screen page."""
import copy
import os
from pathlib import Path
import shutil
import tempfile

from PySide6.QtCore import Property, QTimer, Signal, Slot

from orbits import login, net
from orbits.privileged import run_helper
from orbits.qt.core import Controller, RowModel, local_path, plain, tr


class GreeterPreview:
    """A backend's (process, folder) pair with the interface of the GDM preview session."""

    def __init__(self, process, folder):
        self.process, self.folder = process, folder

    def wait(self):
        try:
            code = self.process.wait()
        finally:
            shutil.rmtree(self.folder, ignore_errors=True)
        if code not in (0, -15, 143):
            raise RuntimeError(tr("The greeter closed unexpectedly (exit code {code})").format(code=code))

    def stop(self):
        if self.process.poll() is None:
            self.process.terminate()


class Form(Controller):
    """Settings described as tabs of sections of rows; one QML form draws them all."""
    tabsChanged = Signal()
    valuesChanged = Signal()

    def _tabs(self):
        return []

    def _values(self):
        return {}

    def _translate(self, tabs):
        """Row texts are written in English by the services."""
        def text(row):
            out = {**row, "label": tr(row["label"]) if row["label"] else "", "subtitle": tr(row["subtitle"]) if row["subtitle"] else ""}
            if "choices" in row:
                out["choices"] = [{**c, "label": tr(str(c["label"])) if c["label"] else ""} for c in row["choices"]]
            return out
        return [{**t, "title": tr(t["title"]), "sections": [
            {"title": tr(s["title"]) if s["title"] else "", "subtitle": tr(s["subtitle"]) if s["subtitle"] else "", "rows": [text(r) for r in s["rows"]]}
            for s in t["sections"] if s["rows"]]} for t in tabs]

    @Property("QVariantList", notify=tabsChanged)
    def tabs(self):
        tabs = self._tabs()
        self._rows = {r["key"]: r for t in tabs for s in t["sections"] for r in s["rows"] if r.get("key")}
        return self._translate(tabs)

    @Property("QVariantMap", notify=valuesChanged)
    def values(self):
        return self._values()

    @Slot(str, "QVariant")
    def setValue(self, key, value):
        self.guard(self._set, key, plain(value))
        self.valuesChanged.emit()

    @Slot(str)
    def trigger(self, action):
        pass


class LoginPage(Form):
    changed = Signal()
    tabRequested = Signal(str)

    def __init__(self, app):
        super().__init__(app)
        self._managers = login.available()
        self._current = self._managers[0] if self._managers else ""
        self.backends, self._rows = {}, {}
        self._dirty = self._busy = False
        self.session, self._composed, self._generation = None, "", 0
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self._compose)

    @property
    def backend(self):
        if not self._current:
            return None
        if self._current not in self.backends:
            self.backends[self._current] = login.backend(self._current)
        return self.backends[self._current]

    # ---- what is being edited
    @Property("QVariantList", constant=True)
    def managers(self):
        active = login.active()
        return [{"id": m, "title": login.NAMES[m], "active": m == active} for m in self._managers]

    manager = Property(str, lambda self: self._current, notify=changed)
    managerName = Property(str, lambda self: login.NAMES.get(self._current, ""), notify=changed)

    @Property(str, constant=True)
    def activeName(self):
        name = login.active()
        return login.NAMES.get(name, name)

    @Slot(str)
    def selectManager(self, name):
        if name in self._managers and name != self._current:
            self._current, self._dirty, self._composed = name, False, ""
            self.backends.pop(name, None)  # read the system again
            self._refresh()

    def _refresh(self):
        self.tabsChanged.emit()
        self.valuesChanged.emit()
        self.changed.emit()
        self._timer.start()

    @Slot()
    def shown(self):
        self._timer.start()

    def _tabs(self):
        return self.backend.tabs() if self.backend else []

    def _values(self):
        """Text settings of SDDM themes are shown as switches and numbers."""
        out = dict(self.backend.values) if self.backend else {}
        for key, row in self._rows.items():
            if row.get("text_bool"):
                out[key] = str(out.get(key, "")).lower() == "true"
            elif row.get("text_number"):
                out[key] = int(out[key]) if str(out.get(key, "")).isdigit() else 0
        return out

    def _set(self, key, value):
        row = self._rows.get(key, {})
        if row.get("text_bool"):
            value = "true" if value else "false"
        elif row.get("text_number"):
            value = str(int(value))
        elif row.get("type") == "image" and value:
            value = local_path(value)
        elif row.get("type") == "spin" and not row.get("decimals"):
            value = int(value)
        self.backend.set(key, value)
        self._dirty = True
        if key in ("theme", "banner_enable"):
            self.tabsChanged.emit()
        self.changed.emit()
        if key.startswith("bg_") or key in ("color_scheme", "theme"):
            self._timer.start()

    def _edited(self):
        self._dirty = True
        self._refresh()

    @Slot(str)
    def trigger(self, action):
        if action == "useDesktop" and self.guard(self.backend.use_desktop_appearance)[0]:
            self._edited()

    # ---- state
    dirty = Property(bool, lambda self: self._dirty, notify=changed)
    busy = Property(bool, lambda self: self._busy, notify=changed)
    previewing = Property(bool, lambda self: self.session is not None, notify=changed)

    @Property("QVariantList", notify=changed)
    def notices(self):
        from orbits.gdm.model import HELPER
        from orbits.system import usr_read_only
        if not self._current:
            return []
        out = []
        if not os.path.exists(HELPER) or not shutil.which("pkexec"):
            out.append({"text": tr("pkexec is not available — changes can't be applied"), "action": "", "id": ""})
        elif self._current == "gdm" and usr_read_only():
            out.append({"text": tr("This system's /usr is read-only, so the login screen can't be changed"), "action": "", "id": ""})
        if self._current != login.active():
            out.append({"text": tr("{name} is installed but isn't the login screen this system starts. Changes are saved for when it is.").format(
                name=login.NAMES[self._current]), "action": "", "id": ""})
        elif self._current == "gdm" and self.backend.update_reset_theme():
            out.append({"text": tr("A system update reset your login screen theme"), "action": tr("Re-apply"), "id": "reapply"})
        return out + [{"text": tr(t), "action": "", "id": ""} for t in (self.backend.limitations() if self.backend else [])]

    # ---- the drawn preview
    previewImage = Property(str, lambda self: self._composed, notify=changed)

    def _compose(self):
        """The picture behind the drawn preview; a monitor layout is composed in a worker."""
        backend = self.backend
        if backend is None:
            return
        values = backend.values
        self._generation += 1
        generation = self._generation
        if values.get("bg_mode") != "image":
            current = getattr(backend, "current_background", "") if values.get("bg_mode") == "default" else ""
            if current and not current.startswith("/") and self._current == "sddm":
                current = str(Path("/usr/share/sddm/themes") / values.get("theme", "") / current)
            self._composed = "local:" + current if current and Path(current).is_file() else ""
            self.changed.emit()
            return
        variant = "light" if values.get("color_scheme") == "prefer-light" else "dark"
        main = values.get(f"bg_image_{variant}") or values.get("bg_image", "")
        monitors = values.get("bg_monitors") or []
        if not monitors:
            self._composed = "local:" + main if main else ""
            self.changed.emit()
            return

        def work():
            from orbits.config import CACHE_DIR
            from orbits.wallpaper_tools import compose_monitors
            folder = CACHE_DIR / "login"
            folder.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=folder) as temporary:
                made = compose_monitors([dict(r, path=r.get(variant) or main) for r in monitors], Path(temporary) / "layout.png")
                os.replace(made, folder / "layout-preview.png")
            return folder / "layout-preview.png"

        def done(path, error):
            if generation == self._generation:
                self._composed = "" if error else "local:" + str(path)
                self.changed.emit()
        net.run_async(work, done)

    @Property("QVariantMap", constant=True)
    def user(self):
        from orbits.gdm.model import login_users
        users = login_users()
        return {"name": users[0][1] if users else tr("User")}

    @Property(str, notify=changed)
    def screenshot(self):
        """The selected SDDM theme's own picture."""
        if self._current != "sddm":
            return ""
        from orbits.login.sddm import themes
        path = themes().get(self.backend.values.get("theme"), {}).get("preview", "")
        return "local:" + path if path else ""

    # ---- loading from other pages
    def set_background_image(self, path):
        if not self.backend:
            self.app.toast(tr("No supported login manager is installed"))
            return
        if "bg_mode" not in self.backend.values or self._current == "sddm" and not self.backend.background_option:
            self.app.toast(tr("The selected login theme has no background option"), 6)
            return
        self.backend.set("bg_image", str(path))
        self.backend.set("bg_mode", "image")
        self._edited()
        self.tabRequested.emit("background")

    def use_font(self, family):
        if not self.backend:
            return
        key = "font_name" if self._current == "gdm" else "font"
        current = str(self.backend.values.get(key) or "Sans 11")
        size = current.rsplit(" ", 1)[-1]
        self.backend.set(key, f"{family} {size if size.replace('.', '').isdigit() else 11}")
        if self._current == "plasmalogin":
            self.backend.set("sync_appearance", True)
        self._edited()
        self.tabRequested.emit("style")

    def match_colors(self, variant):
        from orbits.palettes import nearest_accent
        if self._current == "gdm":
            self.load_values({"accent_color": nearest_accent(variant["accent"]), "text_color": variant["window_fg"]})
        elif self._current == "plasmalogin":
            self.backend.set("sync_appearance", True)
            self.backend.set("accent", variant["accent"])
            self._edited()
        elif self._current == "sddm":
            key = next((k for k in self.backend.values if k.lower() in ("option:accentcolor", "option:accent", "option:highlightcolor")), None)
            if key:
                self.backend.set(key, variant["accent"])
                self._edited()
            else:
                self.app.toast(tr("The selected SDDM theme has no color options"), 6)
        self.tabRequested.emit("style")

    def load_values(self, values):
        """GDM settings saved in a Look; the user still presses Apply."""
        if "gdm" not in self._managers:
            self.app.toast(tr("This Look's login settings are for GDM, which isn't installed"), 6)
            return
        self.selectManager("gdm")
        self.backend.load(values)
        self._edited()

    # ---- applying
    def _set_busy(self, busy):
        self._busy = busy
        self.changed.emit()

    @Slot(str)
    def notice(self, identifier):
        if identifier == "reapply":
            self.apply()

    def _snapshot(self):
        if hasattr(self.backend, "snapshot"):
            return self.backend.snapshot()
        other = copy.copy(self.backend)
        other.values, other.store = copy.deepcopy(self.backend.values), copy.copy(self.backend.store)
        other.store.data = copy.deepcopy(self.backend.store.data)
        return other

    @Slot()
    def apply(self):
        backend, name = self._snapshot(), self._current
        before = copy.deepcopy(self.backend.values)
        self._set_busy(True)

        def finished(ok, message):
            self._busy = False
            if ok:
                self.guard(backend.save_choices)
                if name == self._current and self.backend.values == before:
                    self._dirty = False
                    self.backends.pop(name, None)
                    self._refresh()
                self.app.toast(tr("Login screen updated — log out to see it"), 5)
            else:
                self.app.toast(message, 6)
            self.changed.emit()

        def ready(spec, error):
            if error:
                self._set_busy(False)
                self.app.toast(tr("Couldn't prepare login settings: {value0}").format(value0=error), 6)
                return
            run_helper(["apply", str(spec)] if name == "gdm" else ["login-apply", name, str(spec)], finished)
        net.run_async(backend.write_spec, ready)

    @Slot()
    def revert(self):
        self.backends.pop(self._current, None)
        self._dirty = False
        self._refresh()

    @Slot()
    def reset(self):
        name = self._current
        text = tr("This restores the original GNOME Shell theme, removes all Orbits GDM settings and disables automatic login. Settings made by other tools are left alone.") \
            if name == "gdm" else tr("This removes everything Orbits changed for {name} and restores the values it replaced. Settings made by other tools are left alone.").format(name=login.NAMES[name])

        def finished(ok, message):
            self._busy = False
            if ok:
                self.guard(self.backend.reset)
                self.revert()
            self.app.toast(tr("Login screen restored to defaults") if ok else message, 6)
            self.changed.emit()

        def go(_answer):
            self._set_busy(True)
            run_helper(["reset"] if name == "gdm" else ["login-reset", name], finished)
        self.app.ask(tr("Reset Login Screen?"), text, [("ok", tr("Reset"), "danger")], go)

    @Slot()
    def openBackup(self):
        self.app.openPath("/usr/share/gnome-shell" if self._current == "gdm" else "/etc/sddm.conf.d" if self._current == "sddm" and Path("/etc/sddm.conf.d").is_dir() else "/etc")

    # ---- the real greeter
    @Slot()
    def previewGreeter(self):
        backend = self._snapshot()
        self._set_busy(True)

        def work():
            made = backend.preview()
            return GreeterPreview(*made) if isinstance(made, tuple) else made

        def ready(session, error):
            self._set_busy(False)
            if error:
                self.app.toast(str(error), 8)
                return
            self.session = session
            self.changed.emit()

            def finished(_result, error):
                self.session = None
                self.changed.emit()
                if error:
                    self.app.toast(str(error), 8)
            net.run_async(session.wait, finished)
        net.run_async(work, ready)

    @Slot()
    def stopPreview(self):
        if self.session:
            self.session.stop()

    # ---- monitor layout for per-monitor backgrounds
    @Slot(result="QVariantList")
    def monitors(self):
        from PySide6.QtGui import QGuiApplication
        saved = {r.get("connector"): r for r in self.backend.values.get("bg_monitors") or []}
        out, layouts = [], set()
        for screen in QGuiApplication.screens():
            g = screen.geometry()
            layout = (g.x(), g.y(), g.width(), g.height())
            if layout in layouts:  # mirrored outputs share a background
                continue
            layouts.add(layout)
            old = saved.get(screen.name(), {})
            out.append({"connector": screen.name(), "name": screen.model() or screen.name(), "x": g.x(), "y": g.y(), "width": g.width(),
                        "height": g.height(), "light": old.get("light", ""), "dark": old.get("dark", "")})
        return out


class LockPage(Form):
    """The session's lock screen. Nothing here touches the login screen."""
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        from orbits.desktop import detect, supports_lock_wallpaper
        self.desktop, self.supported_wallpaper = detect(), supports_lock_wallpaper()
        self._read()

    def _read(self):
        from orbits import kde
        from orbits.desktop import lock_wallpaper
        ok, path = self.guard(lock_wallpaper) if self.supported_wallpaper else (True, "")
        self._draft = {"wallpaper": path or ""}
        if self.desktop == "kde":
            self._draft.update(kde.lock_options())
        self._saved = dict(self._draft)

    supported = Property(bool, lambda self: self.supported_wallpaper, constant=True)
    dirty = Property(bool, lambda self: self._draft != self._saved, notify=changed)
    image = Property(str, lambda self: "local:" + self._draft["wallpaper"] if self._draft["wallpaper"] else "", notify=changed)

    @Property(str, constant=True)
    def explanation(self):
        if self.desktop in ("niri", "hyprland"):
            return tr("This compositor leaves locking to a separate program such as swaylock or hyprlock. Change its background in that program's own configuration.")
        return tr("Orbits doesn't know how to change this desktop's lock screen.")

    def _tabs(self):
        from orbits.login.common import row, section
        sections = [section("Background", row("wallpaper", "image", "Image", "Shown when your session is locked"))]
        if self.desktop == "kde":
            sections += [
                section("Locking", row("autolock", "switch", "Lock automatically"),
                        row("timeout", "spin", "After", min=1, max=1440, unit="min", when={"autolock": [True]}),
                        row("lock_on_resume", "switch", "Lock after waking from sleep"),
                        row("grace", "spin", "Allow unlocking without a password for", min=0, max=300, unit="s")),
                section("On the lock screen", row("always_show_clock", "switch", "Always show the clock"),
                        row("show_media", "switch", "Show media controls"))]
        return [{"id": "lock", "title": "Lock Screen", "sections": sections}]

    def _values(self):
        return dict(self._draft)

    def _set(self, key, value):
        self._draft[key] = local_path(value) if key == "wallpaper" else int(value) if key in ("timeout", "grace") else value
        self.changed.emit()

    @Slot()
    def shown(self):
        if self._draft == self._saved:
            self._read()
            self.valuesChanged.emit()
            self.changed.emit()

    @Slot()
    def revert(self):
        self._draft = dict(self._saved)
        self.valuesChanged.emit()
        self.changed.emit()

    @Slot()
    def apply(self):
        from orbits import kde
        from orbits.desktop import set_lock_wallpaper
        from orbits.undo import reversible

        def save():
            for key, value in self._draft.items():
                if value == self._saved.get(key):
                    continue
                if key == "wallpaper":
                    if not value or not Path(value).is_file():
                        raise ValueError(tr("Choose an image that still exists"))
                    set_lock_wallpaper(value)
                else:
                    kde.set_lock_option(key, value)
        if self.guard(reversible("Lock screen updated")(save))[0]:
            self.app.toast(tr("Lock screen updated"))
            self._read()
        self.valuesChanged.emit()
        self.changed.emit()
