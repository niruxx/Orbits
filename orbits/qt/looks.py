"""Saved desktop setups: history, sharing, schedules and the community catalogue."""
import json
from pathlib import Path
import shutil
import tempfile
import time

from PySide6.QtCore import Property, Signal, Slot

from orbits import look_gallery, look_schedule, looks, net
from orbits.config import CONFIG_DIR
from orbits.qt.core import Controller, RowModel, local_path, tr

GALLERY = CONFIG_DIR / "looks-gallery.json"


def when(ts):
    d = time.time() - ts
    if d < 3600:
        return tr("{n} min ago").format(n=max(1, int(d // 60)))
    if d < 86400:
        return tr("{n} h ago").format(n=int(d // 3600))
    return time.strftime("%b %-d, %Y", time.localtime(ts))


class LooksPage(Controller):
    changed = Signal()
    galleryChanged = Signal()
    saved = Signal()
    applyRequested = Signal(str)

    def __init__(self, app):
        super().__init__(app)
        self.store = looks.get_store()
        fields = ("title", "subtitle", "image", "dots")
        self.model, self.history = RowModel(fields, self), RowModel(fields, self)
        self.gallery = RowModel(("title", "author", "image", "description", "busy"), self)
        self.records, self._status, self._generation = {}, "", 0
        self.store.connect("changed", lambda *_: self.reload())
        self.reload()

    @Property("QObject*", constant=True)
    def rows(self):
        return self.model

    @Property("QObject*", constant=True)
    def historyRows(self):
        return self.history

    @Property("QObject*", constant=True)
    def galleryRows(self):
        return self.gallery

    galleryStatus = Property(str, lambda self: self._status, notify=galleryChanged)

    @staticmethod
    def _row(look):
        image = look.get("screenshot") or looks.preview_path(look)
        colors = look.get("app_colors") or {}
        variant = (colors.get("palette") or {}).get("dark") or (colors.get("palette") or {}).get("light") or {}
        return {"key": look["_dir"], "title": look.get("name", tr("Look")), "subtitle": looks.summary(look) or when(look.get("created", 0)),
                "image": "local:" + image if image and Path(image).is_file() else "",
                "dots": [variant[r] for r in ("window_bg", "accent", "window_fg") if variant.get(r)]}

    def reload(self):
        self.model.set_rows([self._row(k) for k in self.store.looks()])
        self.history.set_rows([{**self._row(k), "subtitle": when(k.get("created", 0)) + " · " + looks.summary(k)} for k in self.store.history()])
        self.changed.emit()

    def _find(self, key):
        return next((k for k in [*self.store.looks(), *self.store.history()] if k["_dir"] == key), None)

    # ---- saving
    @Slot(str, result="QVariantMap")
    def saveDefaults(self, key):
        look = self._find(key) or {}
        return {"name": look.get("name", time.strftime("My Look %b %-d")), "login": bool(look.get("login"))}

    @Slot(str, str, bool, bool)
    def save(self, key, name, login, screenshot):
        ok, look = self.guard(looks.capture, name.strip() or tr("My Look"), include_login=login)
        if not ok:
            return

        def store(path=None, error=None):
            if path:
                look["screenshot"] = path
            if self.guard(self.store.save, look, key or None)[0]:
                text = tr("Saved “{name}”").format(name=look["name"])
                self.app.toast(text + (" " + tr("without a screenshot: {error}").format(error=error) if error else ""), 6 if error else 3)
                self.saved.emit()
        if screenshot:
            from orbits.screenshot import capture
            capture(store)
        else:
            store()

    @Slot(str)
    def keep(self, key):
        snapshot = dict(self._find(key) or {})
        if snapshot:
            snapshot["name"] = snapshot["name"].replace("Before “", "").rstrip("”") + " (restored)"
            snapshot.pop("_dir", None)
            if self.guard(self.store.save, snapshot)[0]:
                self.app.toast(tr("Saved as a Look"))

    @Slot(str, str)
    def rename(self, key, name):
        look = self._find(key)
        if look and name.strip():
            self.guard(self.store.rename, look, name.strip())

    @Slot(str)
    def remove(self, key):
        look = self._find(key)
        if look:
            self.app.ask(tr('Delete “{value0}”?').format(value0=look.get("name")), tr("Installed themes and fonts stay."),
                         [("ok", tr("Delete"), "danger")], lambda _a: self.guard(self.store.delete, look))

    # ---- applying
    @Slot(str, result="QVariantList")
    def components(self, key):
        look = self._find(key) or {}
        return [{"id": k, "label": tr(label), "checked": k != "login"} for k, label in looks.COMPONENTS.items() if k != "login" or look.get("login")]

    @Slot(str, result=str)
    def nameOf(self, key):
        return (self._find(key) or {}).get("name", "")

    @Slot(str, "QVariantList")
    def apply(self, key, components):
        look, selected = self._find(key), set(components)
        if not selected:
            self.app.toast(tr("Select at least one part to apply"))
            return

        def done(notes):
            text = tr("Applied selected parts of “{name}”").format(name=look.get("name"))
            self.app.toast(text + (" · " + "; ".join(notes[:3]) if notes else ""), 6)
        self.guard(lambda: looks.LookApplier(look, self.app.window_adapter, "login" in selected, done, components=selected).start())

    # ---- files
    @Slot(str, result=str)
    def exportName(self, key):
        name = (self._find(key) or {}).get("name", "look")
        return ("".join(c if c.isalnum() or c in " -_" else "-" for c in name).strip() or "look") + ".orbits"

    @Slot(str, str)
    def exportLook(self, key, url):
        path = Path(local_path(url))
        ok, _ = self.guard(self.store.export, self._find(key), path)
        if ok:
            self.app.toast(tr('Exported to {value0}').format(value0=path.name))

    @Slot(str, str)
    def share(self, key, folder):
        ok, path = self.guard(look_gallery.export_bundle, self.store, self._find(key), local_path(folder))
        if ok:
            self.app.toast(tr('Saved Look, screenshot and {value0}; share the folder or host it over HTTPS').format(value0=path.name), 7)

    @Slot(str)
    def importFile(self, url):
        self.import_path(Path(local_path(url)))

    def import_path(self, path, after=None):
        def done(look, error):
            if after:
                after()
            if error:
                self.app.toast(tr("Couldn't import: {value0}").format(value0=error), 6)
                return
            self.store.emit("changed")
            self.app.toast(tr('Imported “{value0}”').format(value0=look["name"]), 6, tr("Apply"), lambda: self.applyRequested.emit(look["_dir"]))
        net.run_async(lambda: self.store.import_file(path, notify=False), done)

    # ---- schedule
    @Slot(result="QVariantMap")
    def schedule(self):
        config = look_schedule.load_config()
        return {"enabled": bool(config.get("enabled")), "mode": config.get("mode", "daynight"), "day": config.get("day") or "",
                "night": config.get("night") or "", "day_start": config.get("day_start", "07:00"), "night_start": config.get("night_start", "19:00"),
                "weekdays": {str(d): config.get("weekdays", {}).get(str(d)) or "" for d in range(7)},
                "choices": [{"value": "", "label": tr("No Change")}, *({"value": Path(k["_dir"]).name, "label": k["name"]} for k in self.store.looks())]}

    @Slot("QVariantMap")
    def saveSchedule(self, config):
        def done(_result, error):
            self.app.toast(str(error) if error else tr("Look schedule saved"), 6 if error else 3)
            if not error:
                self.saved.emit()
        net.run_async(lambda: look_schedule.configure(config), done)

    # ---- community catalogue
    @Slot(result=str)
    def galleryLocation(self):
        try:
            return json.loads(GALLERY.read_text()).get("location", "")
        except (OSError, ValueError):
            return ""

    @Slot(str)
    def loadGallery(self, location):
        location = local_path(location.strip())
        if not location:
            self._status = tr("No public catalogue is configured. Open a catalogue shared by another Orbits user.")
            self.galleryChanged.emit()
            return
        self._generation += 1
        generation, self._status = self._generation, tr("Loading community Looks…")
        self.galleryChanged.emit()

        def done(records, error):
            if generation != self._generation:
                return
            self.records = {} if error else {str(i): r for i, r in enumerate(records)}
            self.gallery.set_rows([{
                "key": k, "title": r["name"], "author": r["author"], "description": r["description"] or tr("No description supplied"), "busy": False,
                "image": r["screenshot"] if r["screenshot"].startswith("https://") else "local:" + r["screenshot"] if r["screenshot"] else ""}
                for k, r in self.records.items()])
            if error:
                self._status = str(error)
            else:
                GALLERY.write_text(json.dumps({"location": location}))
                self._status = tr("{n} Looks available").format(n=len(records)) if records else tr("This catalogue has no Looks yet")
            self.galleryChanged.emit()
        net.run_async(lambda: look_gallery.load_catalog(location), done)

    @Slot(str)
    def importRecord(self, key):
        folder = Path(tempfile.mkdtemp(prefix="orbits-gallery-"))
        self.gallery.update(key, busy=True)

        def finish():
            shutil.rmtree(folder, ignore_errors=True)
            self.gallery.update(key, busy=False)

        def done(path, error):
            if error:
                finish()
                self.app.toast(str(error), 6)
            else:
                self.import_path(path, finish)
        net.run_async(lambda: look_gallery.fetch_look(self.records[key], folder / "look.orbits"), done)
