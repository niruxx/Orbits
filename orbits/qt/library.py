"""Installed wallpapers, plus the editing, rotation, slideshow and monitor tools built on them."""
from pathlib import Path
import random
import tempfile

from PySide6.QtCore import Property, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication

from orbits import net, rotation
from orbits.config import settings
from orbits.library import IMAGE_EXTS, get_library
from orbits.qt.core import Controller, RowModel, local_path, tr
from orbits.sources import BY_ID, SOURCES


def source_name(entry):
    source = BY_ID.get(entry["source"])
    return source.name if source else tr("Imported")


def preview_of(record):
    return "local:" + (record.get("preview") or record["light"])


class LibraryController(Controller):
    changed = Signal()
    opened = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.lib = get_library()
        self.model = RowModel(("title", "subtitle", "image", "current", "favorite", "count"), self)
        self._filter, self._query, self._collection, self._open = "all", "", "", None
        self.lib.connect("changed", lambda *_: self.refresh())
        self.refresh()

    @Property("QObject*", constant=True)
    def rows(self):
        return self.model

    @Property("QVariantList", constant=True)
    def filters(self):
        return [{"value": v, "label": tr(label)} for v, label in
                [("all", "All"), ("favorites", "Favorites"), *((s.id, s.name) for s in BY_ID.values()), ("local", "Imported")]]

    total = Property(int, lambda self: len(self.lib.items), notify=changed)
    filter = Property(str, lambda self: self._filter, notify=changed)
    query = Property(str, lambda self: self._query, notify=changed)
    collection = Property(str, lambda self: self._collection, notify=changed)
    collections = Property("QStringList", lambda self: self.lib.collections(), notify=changed)

    @Slot(str)
    def setFilter(self, value):
        self._filter = value
        self.refresh()

    @Slot(str)
    def setQuery(self, value):
        self._query = value.strip().lower()
        self.refresh()

    @Slot(str)
    def setCollection(self, value):
        self._collection = value
        self.refresh()

    @Slot()
    def shown(self):
        self.lib.reload_index()
        self.refresh()

    def _matches(self, e):
        if self._filter == "favorites" and not e.get("favorite"):
            return False
        if self._filter not in ("all", "favorites") and e["source"] != self._filter:
            return False
        if self._collection and self._collection not in e.get("collections", []):
            return False
        return not self._query or self._query in e["title"].lower()

    def refresh(self):
        if self._collection not in self.lib.collections():
            self._collection = ""
        current = self.lib.current_uri()
        self.model.set_rows([{
            "key": e["key"], "title": e["title"], "subtitle": e.get("author") or source_name(e), "image": preview_of(e["files"][0]),
            "current": any(Path(f["light"]).as_uri() == current for f in e["files"]), "favorite": bool(e.get("favorite")),
            "count": len(e["files"])} for e in self.lib.sorted_items() if self._matches(e)])
        self.changed.emit()

    # ---- applying
    def apply_record(self, entry, record, lockscreen=None):
        lock = settings.get("apply_lockscreen_too") if lockscreen is None else lockscreen
        ok, _ = self.guard(self.lib.apply, record, desktop=True, lockscreen=lock)
        if ok:
            self.app.toast(tr('Wallpaper set to “{value0}”').format(value0=entry["title"]))
        return ok

    def lock_record(self, record):
        ok, _ = self.guard(self.lib.apply, record, desktop=False, lockscreen=True)
        if ok:
            self.app.toast(tr("Lock screen background updated"))

    @Slot(str, int)
    def apply(self, key, index=0):
        entry = self.lib.items.get(key)
        if entry:
            self.apply_record(entry, entry["files"][index])

    @Slot(str, int)
    def setLockScreen(self, key, index):
        self.lock_record(self.lib.items[key]["files"][index])

    @Slot(str, int)
    def useForLogin(self, key, index):
        self.app.useForLogin(self.lib.items[key]["files"][index]["light"])

    @Slot(str, int)
    def useForColors(self, key, index):
        record = self.lib.items[key]["files"][index]
        self.app.navigate("app-colors")
        self.app.colors.from_wallpaper(record.get("preview") or record["light"])

    @Slot(str)
    def toggleFavorite(self, key):
        self.guard(self.lib.set_favorite, key, not self.lib.items[key].get("favorite"))

    @Slot(str, str)
    def saveCollections(self, key, names):
        self.guard(self.lib.set_collections, key, names.split(","))

    @Slot(str)
    def uninstall(self, key):
        title = self.lib.items[key]["title"]
        ok, _ = self.guard(self.lib.uninstall, key)
        if ok:
            self.app.toast(tr('Uninstalled “{value0}”').format(value0=title))

    @Slot(str, int)
    def showInFiles(self, key, index):
        self.app.show_in_files(self.lib.items[key]["files"][index]["light"])

    @Slot()
    def openFolder(self):
        from orbits.config import download_dir
        self.app.openPath(str(download_dir()))

    # ---- detail
    @Slot(str)
    def open(self, key):
        if key in self.lib.items:
            self._open = key
            self.opened.emit()

    @Slot(str, result="QVariantMap")
    def entry(self, key):
        from orbits.desktop import supports_lock_wallpaper
        e = self.lib.items.get(key)
        if e is None:
            return {}
        count = len(e["files"])
        return {"key": key, "title": e["title"], "url": e.get("page_url") or "", "favorite": bool(e.get("favorite")),
                "collections": ", ".join(e.get("collections", [])), "canLock": supports_lock_wallpaper(),
                "meta": " · ".join(x for x in (e.get("author") and tr("by {name}").format(name=e["author"]), source_name(e),
                                               f"{count} " + (tr("wallpapers") if count > 1 else tr("wallpaper"))) if x),
                "files": [{"image": preview_of(f), "dark": bool(f.get("dark")), "name": f.get("name", "")} for f in e["files"][:60]]}

    openKey = Property(str, lambda self: self._open or "", notify=opened)

    # ---- importing
    @Slot("QVariantList")
    def importFiles(self, urls):
        """Decode and scan off the UI thread; publish to the library on it."""
        from contextlib import ExitStack
        from orbits.image_safety import normalize_images
        paths = [p for p in map(local_path, urls) if Path(p).suffix.lower() in IMAGE_EXTS]
        if not paths:
            self.app.toast(tr("No supported images found"))
            return
        self.app.toast(tr("Importing…"))
        stack = ExitStack()

        def work():
            prepared = []
            try:
                for path in paths:
                    folder = stack.enter_context(tempfile.TemporaryDirectory(prefix="orbits-import-ui-"))
                    count = 200 if Path(path).suffix.lower() in (".heic", ".heif") else 1
                    prepared.append((Path(path).stem, normalize_images(path, folder, frames=count, publisher=True)))
                return prepared
            except Exception:
                stack.close()
                raise

        def publish(prepared, error):
            with stack:
                if error:
                    self.app.toast(tr('Import failed: {value0}').format(value0=error), 6)
                    return

                def add():
                    for title, frames in prepared:
                        if len(frames) > 1:
                            self.lib.create_slideshow([(i * 86400 // len(frames), f) for i, f in enumerate(frames)], title)
                        else:
                            self.lib.add_generated(frames[0], title)
                if self.guard(add)[0]:
                    self.app.toast(tr("Imported {count} wallpapers").format(count=len(prepared)))
        net.run_async(work, publish)

    # ---- picker lists shared with the login page and tools
    @Slot(result="QVariantList")
    def images(self):
        return [{"label": e["title"] + (f" · {f['name']}" if len(e["files"]) > 1 and f.get("name") else ""),
                 "value": f.get("preview") or f["light"], "image": preview_of(f)}
                for e in self.lib.sorted_items() for f in e["files"] if not (f.get("preview") or f["light"]).endswith(".xml")]


class WallpaperTools(Controller):
    editorChanged = Signal()
    duplicatesFound = Signal("QVariantList")
    saved = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.lib = app.library.lib
        self._temporary = tempfile.TemporaryDirectory(prefix="orbits-edit-")
        self._path = self._preview = ""
        self._generation, self._options = 0, {}
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._render)

    @Property("QVariantMap", constant=True)
    def support(self):
        from orbits.desktop import supports_lock_wallpaper, supports_slideshows, supports_spanned_wallpaper
        return {"slideshows": supports_slideshows(), "spanned": supports_spanned_wallpaper(), "lock": supports_lock_wallpaper()}

    # ---- rotation
    @Slot(result="QVariantMap")
    def rotation(self):
        return {"minutes": 30, "mode": "library", "source": "wallhaven", "query": "", "collection": "", "enabled": False,
                "daily": False, "favorites": False, "lockscreen": False, **rotation.load_config()}

    @Property("QVariantList", constant=True)
    def sources(self):
        return [{"value": s.id, "label": s.name} for s in SOURCES]

    @Slot("QVariantMap")
    def saveRotation(self, config):
        config = {**config, "minutes": int(config["minutes"])}

        def done(_result, error):
            self.app.toast(str(error) if error else tr("Wallpaper schedule saved"), 6 if error else 3)
            if not error:
                self.saved.emit()
        net.run_async(lambda: rotation.configure(config), done)

    @Slot("QVariantMap")
    def rotateNow(self, config):
        def use(record):
            if self.guard(self.lib.apply, record, lockscreen=bool(config["lockscreen"]))[0]:
                self.app.toast(tr("Wallpaper rotated"))
        if config["mode"] == "library":
            files = rotation.candidates(self.lib.items.values(), config)
            if not files:
                self.app.toast(tr("No wallpapers match this selection"))
                return
            current = self.lib.current_uri()
            use(random.choice([f for f in files if Path(f["light"]).as_uri() != current] or files))
            return
        source = BY_ID["bing" if config["mode"] == "bing" else config["source"]]

        def fetched(result, error):
            items = [i for i in result[0] if i.downloads] if result else []
            if error or not items:
                self.app.toast(str(error) if error else tr("No wallpapers found"), 6)
                return
            item = items[0] if config["mode"] == "bing" else random.choice(items)
            if self.lib.is_installed(item.key):
                use(self.lib.items[item.key]["files"][0])
            else:
                self.lib.install(item, None, lambda entry, err: self.app.toast(str(err), 6) if err else use(entry["files"][0]))
        net.run_async(source.fetch, fetched, config["query"], "", "", 1)

    # ---- slideshow, monitors, duplicates
    @Slot(str, float, "QVariantList")
    def createSlideshow(self, title, transition, frames):
        def create():
            prepared = []
            for frame in frames:
                hour, minute = map(int, frame["time"].split(":"))
                if not (0 <= hour <= 23 and 0 <= minute <= 59):
                    raise ValueError(tr("Use times from 00:00 to 23:59"))
                prepared.append((hour * 3600 + minute * 60, frame["path"]))
            return self.lib.create_slideshow(prepared, title.strip() or tr("Daily Wallpaper"), transition)
        ok, entry = self.guard(create)
        if ok and self.app.library.apply_record(entry, entry["files"][0]):
            self.saved.emit()

    @Slot(result="QVariantList")
    def monitors(self):
        return [{"name": s.model() or s.name(), "connector": s.name(), "x": s.geometry().x(), "y": s.geometry().y(),
                 "width": s.geometry().width(), "height": s.geometry().height()} for s in QGuiApplication.screens()]

    @Slot("QVariantList")
    def composeMonitors(self, assignments):
        from orbits.wallpaper_tools import compose_monitors
        rows = [{**{k: int(a[k]) for k in ("x", "y", "width", "height")}, "path": a["path"]} for a in assignments]
        self._generate(lambda target: compose_monitors(rows, target), tr("Per-Monitor Wallpaper"), "spanned")

    def _generate(self, make, title, options="zoom"):
        def work():
            with tempfile.TemporaryDirectory(prefix="orbits-generated-") as folder:
                return make(Path(folder) / "image.png").read_bytes()

        def done(data, error):
            if error:
                self.app.toast(str(error), 6)
                return
            with tempfile.TemporaryDirectory(prefix="orbits-generated-") as folder:
                path = Path(folder) / "image.png"
                path.write_bytes(data)
                ok, entry = self.guard(self.lib.add_generated, path, title, options=options)
            if ok and self.app.library.apply_record(entry, entry["files"][0]):
                self.saved.emit()
        net.run_async(work, done)

    @Slot()
    def findDuplicates(self):
        from orbits.wallpaper_tools import duplicate_groups
        self.app.toast(tr("Checking wallpaper contents…"))
        snapshot = list(self.lib.items.values())

        def done(groups, error):
            if error:
                self.app.toast(str(error), 6)
                return
            self.duplicatesFound.emit([[{"title": self.lib.items.get(k, {}).get("title", k), "path": p} for k, p in g] for g in groups])
        net.run_async(lambda: duplicate_groups(snapshot), done)

    # ---- editor
    @Slot(str, int)
    def edit(self, key, index):
        record = self.lib.items[key]["files"][index]
        self._path = record.get("preview") or record["light"]
        self._preview, self._options = "local:" + self._path, {}
        self._generation += 1
        self.editorChanged.emit()

    editorPreview = Property(str, lambda self: self._preview, notify=editorChanged)

    @Slot("QVariantMap")
    def preview(self, options):
        self._options = options
        self._timer.start()

    @staticmethod
    def _arguments(options):
        return {"crop": tuple(options[k] / 100 for k in ("left", "top", "right", "bottom")), "blur": options["blur"],
                "dim": options["dim"] / 100, "tint_amount": options["tintAmount"] / 100, "tint": options["tint"]}

    def _render(self):
        from orbits.wallpaper_tools import edit_image
        self._generation += 1
        generation, arguments = self._generation, self._arguments(self._options)
        target = Path(self._temporary.name) / f"preview-{generation}.png"

        def done(path, error):
            if generation == self._generation and not error:
                self._preview = "local:" + str(path)
                self.editorChanged.emit()
        net.run_async(lambda: edit_image(self._path, target, **arguments), done)

    @Slot("QVariantMap")
    def saveEdited(self, options):
        from orbits.wallpaper_tools import edit_image
        path, arguments = self._path, self._arguments(options)
        self._generate(lambda target: edit_image(path, target, **arguments), tr("Edited Wallpaper"))


class Transfers(Controller):
    """Downloads and updates."""
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        from orbits.downloads import get_manager, subscribe
        from orbits.updates import get_checker
        self.manager, self.checker = get_manager(), get_checker()
        self.downloads = RowModel(("title", "jobState", "stateLabel", "detail", "progress", "error"), self)
        self.updates = RowModel(("title", "detail", "image", "kind", "busy"), self)
        self.running = set()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._refresh_downloads)
        self._unsubscribe = subscribe(self._schedule)
        self.checker.connect("changed", lambda *_: self._refresh_updates())
        self._refresh_downloads()
        self._refresh_updates()

    @Property("QObject*", constant=True)
    def downloadRows(self):
        return self.downloads

    @Property("QObject*", constant=True)
    def updateRows(self):
        return self.updates

    active = Property(int, lambda self: sum(r["jobState"] in ("queued", "downloading") for r in self.downloads.rows), notify=changed)
    updateCount = Property(int, lambda self: len(self.checker.updates), notify=changed)
    checking = Property(bool, lambda self: self.checker.checking, notify=changed)

    @Property(str, notify=changed)
    def lastChecked(self):
        import time
        ago = time.time() - self.checker.last_checked
        when = tr("never") if not self.checker.last_checked else tr("just now") if ago < 90 else \
            tr("{n} minutes ago").format(n=int(ago // 60)) if ago < 3600 else \
            tr("{n} hours ago").format(n=int(ago // 3600)) if ago < 86400 else tr("{n} days ago").format(n=int(ago // 86400))
        text = tr("Last checked {when}").format(when=when)
        if self.checker.errors:
            text += " · " + tr("{n} source(s) couldn't be reached").format(n=len(self.checker.errors))
        return text

    @Property(bool, notify=changed)
    def automatic(self):
        return bool(settings.get("auto_check_updates", True))

    @Slot(bool)
    def setAutomatic(self, value):
        settings.set("auto_check_updates", value)
        self.changed.emit()

    def _schedule(self):
        if not self._timer.isActive():
            self._timer.start()

    def _refresh_downloads(self):
        states = {"queued": tr("Queued"), "downloading": tr("Downloading"), "paused": tr("Paused"), "cancelled": tr("Cancelled"),
                  "completed": tr("Completed"), "failed": tr("Failed")}
        self.downloads.set_rows([{
            "key": j.id, "title": j.label, "jobState": j.state, "stateLabel": states[j.state],
            "progress": j.received / j.total if j.total else (1.0 if j.state == "completed" else 0.0),
            "detail": f"{tr(j.scan_result)} · {tr(j.publisher_result)}", "error": j.error}
            for j in list(self.manager.jobs.values())[::-1]])
        self.changed.emit()

    @Slot(str)
    def toggle(self, identifier):
        job = self.manager.jobs.get(identifier)
        if job:
            self.guard(self.manager.resume if job.state == "paused" else self.manager.pause, job)

    @Slot(str)
    def cancel(self, identifier):
        job = self.manager.jobs.get(identifier)
        if job:
            self.guard(self.manager.cancel, job)

    @Slot()
    def clearFinished(self):
        self.guard(self.manager.clear_finished)

    # ---- updates
    def _refresh_updates(self):
        import time
        from orbits.updates import _ts
        date = lambda ts: time.strftime("%b %-d, %Y", time.localtime(ts)) if ts else tr("unknown")
        self.updates.set_rows([{
            "key": u.key, "title": u.title, "kind": u.kind, "image": u.preview or "", "busy": u.key in self.running,
            "detail": tr('{value0} · updated {value1} · installed {value2}').format(
                value0=u.kind, value1=date(_ts(u.remote_changed)), value2=date(u.installed_at))}
            for u in sorted(self.checker.updates, key=lambda u: (u.kind, u.title.lower()))])
        self.changed.emit()

    @Slot()
    def shown(self):
        if not self.checker.last_checked and not self.checker.checking:
            self.checker.check()

    @Slot()
    def check(self):
        self.checker.check()

    @Slot(str)
    def update(self, key):
        self._update(next((u for u in self.checker.updates if u.key == key), None))

    def _update(self, update, after=None):
        if update is None or update.key in self.running:
            return
        self.running.add(update.key)
        self._refresh_updates()

        def done(ok, message):
            self.running.discard(update.key)
            self.app.toast(tr("Updated “{name}”").format(name=update.title) if ok else
                           tr("Couldn't update “{name}”: {error}").format(name=update.title, error=message), 3 if ok else 6)
            self._refresh_updates()
            if after:
                after()
        self.guard(self.checker.apply, update, done)

    @Slot()
    def updateAll(self):
        queue = [u for u in self.checker.updates if u.key not in self.running]

        def step():
            if queue:
                self._update(queue.pop(0), step)
        step()
