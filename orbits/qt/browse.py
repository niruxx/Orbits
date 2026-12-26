"""Catalogue pages: wallpapers, themes and boot themes share one controller."""
import re

from PySide6.QtCore import QLocale, Property, Signal, Slot
from PySide6.QtGui import QGuiApplication

from orbits import net
from orbits.config import settings
from orbits.qt.core import Controller, RowModel, tr

FIELDS = ("title", "author", "image", "installed", "busy", "progress", "resolution", "source")


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def item_resolution(item):
    """Use the store's value, else a size named in the title or files."""
    if item.resolution:
        return item.resolution
    sizes = re.findall(r"(?<!\d)(\d{3,5})\s*[x×]\s*(\d{3,5})(?!\d)", " ".join([item.title, *(d.name for d in item.downloads)]))
    return "%sx%s" % max(sizes, key=lambda s: int(s[0]) * int(s[1])) if sizes else ""


def day(value):
    from datetime import datetime
    try:
        return QLocale().toString(datetime.fromisoformat(value).date(), QLocale.FormatType.ShortFormat)
    except (TypeError, ValueError):
        return str(value or "")


class Browse(Controller):
    fields = FIELDS
    changed = Signal()
    filtersChanged = Signal()

    def __init__(self, app, source, store, kind="wallpaper"):
        super().__init__(app)
        self.source, self.store, self.kind = source, store, kind
        self.items, self.model = {}, RowModel(self.fields, self)
        self._query = self._category = ""
        self._sort = source.sorts[0][0] if source.sorts else ""
        if source.categories:
            self._category = source.categories[0][0]
        self._hide_installed = self._fits_screen = False
        self._state, self._error, self._offline = "idle", "", False
        self._loading, self._more, self._page, self._generation = False, True, 1, 0
        self.install_options = {}
        store.connect("changed", lambda *_: self.refresh())

    # ---- state
    title = Property(str, lambda self: tr(self.source.name), constant=True)
    subtitle = Property(str, lambda self: tr(self.source.tagline), constant=True)
    sourceId = Property(str, lambda self: self.source.id, constant=True)
    itemKind = Property(str, lambda self: self.kind, constant=True)
    supportsSearch = Property(bool, lambda self: self.source.supports_search, constant=True)
    applyLabel = Property(str, lambda self: self.apply_label(), constant=True)

    def apply_label(self):
        return tr("Set as Wallpaper") if self.kind == "wallpaper" else tr("Apply")

    @Property("QVariantList", constant=True)
    def sorts(self):
        return [{"value": v, "label": tr(label)} for v, label in self.source.sorts]

    @Property("QVariantList", constant=True)
    def categories(self):
        return [{"value": v, "label": tr(label)} for v, label in self.source.categories]

    @Property("QObject*", constant=True)
    def rows(self):
        return self.model

    state = Property(str, lambda self: self._state, notify=changed)
    error = Property(str, lambda self: self._error, notify=changed)
    offline = Property(bool, lambda self: self._offline, notify=changed)
    loadingMore = Property(bool, lambda self: self._loading and self._page > 1, notify=changed)
    hasMore = Property(bool, lambda self: self._more, notify=changed)
    query = Property(str, lambda self: self._query, notify=filtersChanged)
    sort = Property(str, lambda self: self._sort, notify=filtersChanged)
    category = Property(str, lambda self: self._category, notify=filtersChanged)
    hideInstalled = Property(bool, lambda self: self._hide_installed, notify=filtersChanged)
    fitsScreen = Property(bool, lambda self: self._fits_screen, notify=filtersChanged)

    # ---- filters
    @Slot(str)
    def setQuery(self, value):
        if value.strip() != self._query:
            self._query = value.strip()
            self.reload()

    @Slot(str)
    def setSort(self, value):
        if value != self._sort and value in dict(self.source.sorts):
            self._sort = value
            self.reload()

    @Slot(str)
    def setCategory(self, value):
        if value != self._category:
            self._category = value
            self.reload()

    @Slot(bool)
    def setHideInstalled(self, value):
        self._hide_installed = value
        self.filtersChanged.emit()
        self.refresh()

    @Slot(bool)
    def setFitsScreen(self, value):
        self._fits_screen = value
        self.filtersChanged.emit()
        self.refresh()

    def _visible(self, item):
        if self._hide_installed and self.store.is_installed(item.key):
            return False
        if self._fits_screen:
            from orbits.wallpaper_tools import fits_resolution
            screen = QGuiApplication.primaryScreen()
            if screen:
                size, scale = screen.size(), screen.devicePixelRatio()
                return fits_resolution(item_resolution(item), round(size.width() * scale), round(size.height() * scale))
        return True

    def _row(self, item):
        busy = item.key in self.store.busy
        return {"key": item.key, "title": item.title, "author": item.author or item.stats,
                "image": item.thumb_url or item.preview_url, "installed": self.store.is_installed(item.key), "busy": busy,
                "progress": self.store.busy.get(item.key, 0.0) if busy else 0.0, "resolution": item_resolution(item),
                "source": self.source.name}

    def refresh(self):
        self.model.set_rows([self._row(i) for i in self.items.values() if self._visible(i)])
        self.changed.emit()

    # ---- loading
    @Slot()
    def ensureLoaded(self):
        if self._state == "idle":
            self.reload()

    @Slot()
    def reload(self):
        self._generation += 1
        self._page, self._more, self._loading, self._state, self._error = 1, True, False, "loading", ""
        self.items = {}
        self.model.set_rows([])
        self.filtersChanged.emit()
        self.loadMore()

    @Slot()
    def loadMore(self):
        if self._loading or not self._more:
            return
        self._loading = True
        generation, page = self._generation, self._page
        self.changed.emit()

        def done(result, error):
            if generation != self._generation:
                return
            self._loading = False
            if error:
                if page == 1:
                    self._state, self._error = "error", str(error)
                else:
                    self._more = False  # retry through refresh rather than in a loop
                    self.app.toast(tr("Couldn't load more: {value0}").format(value0=error), 6)
                self.changed.emit()
                return
            (items, self._more), cached = result
            self._offline = cached or bool(settings.get("offline", False))
            fresh = [i for i in items if i.key not in self.items]
            self.items.update((i.key, i) for i in fresh)
            self.model.extend([self._row(i) for i in fresh if self._visible(i)])
            self._state = "ready" if self.items else "empty"
            self._page += 1
            self.changed.emit()
        net.run_async(net.with_status, done, self.source.fetch, self._query, self._sort, self._category, page)

    # ---- actions
    @Slot(str)
    def install(self, key):
        self.start_install(self.items.get(key))

    @Slot(str)
    def installAndApply(self, key):
        self.start_install(self.items.get(key), apply=True)

    def start_install(self, item, download=None, apply=False):
        if item is None:
            return
        if self.store.is_installed(item.key):
            if apply:
                self.apply_entry(self.store.items[item.key])
            return

        def progress(fraction):
            self.model.update(item.key, progress=fraction)

        def done(entry, error):
            if error:
                self.app.toast(tr('Install failed: {value0}').format(value0=error), 6)
            elif apply:
                self.apply_entry(entry)
            else:
                self.app.toast(self._describe(entry, item), 5, self.applyLabel, lambda: self.apply_entry(entry))
        self.guard(self.store.install, item, download, done, progress, **self.install_options)

    def _describe(self, entry, item):
        count = len(entry.get("files", []))
        return tr("Installed “{name}”").format(name=item.title) + (f" · {count} " + tr("wallpapers") if count > 1 else "")

    def apply_entry(self, entry):
        self.app.library.apply_record(entry, entry["files"][0])

    @Slot(str)
    def apply(self, key):
        entry = self.store.items.get(key)
        if entry:
            self.apply_entry(entry)

    @Slot(str)
    def uninstall(self, key):
        self.uninstall_then(key)

    def uninstall_then(self, key, after=None):
        def done(ok, message):
            if not ok:
                self.app.toast(message, 6)
            elif after:
                after()
        if hasattr(self.store, "kind") or hasattr(self.store, "loader"):
            self.guard(self.store.uninstall, key, done)
        else:
            ok, _ = self.guard(self.store.uninstall, key)
            if ok:
                done(True, "")

    @Slot(str)
    def openDetail(self, key):
        if key in self.items:
            self.app.detail.open(self, self.items[key])


class Detail(Controller):
    """The selected catalogue item, with ratings, changelog and comments where the store offers them."""
    changed = Signal()
    storeChanged = Signal()
    opened = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.browse = self.item = self._handler = None
        self.comments = RowModel(("title", "text", "date", "reply"), self)
        self._store, self._comments_state, self._comment_page = {}, "none", 0

    def open(self, browse, item):
        self.close()
        self.browse, self.item = browse, item
        self._handler = browse.store.connect("changed", lambda *_: self.changed.emit())
        self._store, self._comment_page, self._comments_state = {}, 0, "none"
        self.comments.set_rows([])
        self.changed.emit()
        if callable(getattr(browse.source, "fetch_details", None)):
            self.loadStore()
            self.loadComments()
        self.storeChanged.emit()
        self.opened.emit()

    @Slot()
    def close(self):
        if self._handler is not None:
            self.browse.store.disconnect(self._handler)
            self._handler = None

    @Property("QVariantMap", notify=changed)
    def info(self):
        if self.item is None:
            return {}
        item, store = self.item, self.browse.store
        from orbits.desktop import supports_lock_wallpaper
        from orbits.theme_sources import web_url
        installed = store.is_installed(item.key)
        return {"key": item.key, "title": item.title, "kind": self.browse.kind,
                "meta": " · ".join(x for x in (item.author and tr("by {name}").format(name=item.author), item.resolution, item.stats) if x),
                "image": item.preview_url or item.thumb_url, "thumb": item.thumb_url, "description": item.description[:900],
                "colors": item.colors[:6], "url": web_url(item.page_url) or "", "installed": installed,
                "busy": item.key in store.busy, "progress": store.busy.get(item.key, 0.0) or 0.0, "applyLabel": self.browse.applyLabel,
                "canApply": self.browse.kind != "boot", "files": [{"name": d.name, "size": human_size(d.size) if d.size else ""} for d in item.downloads]
                if len(item.downloads) > 1 else [], "canLock": self.browse.kind == "wallpaper" and supports_lock_wallpaper()}

    @Property("QVariantMap", notify=storeChanged)
    def store(self):
        return self._store

    commentsState = Property(str, lambda self: self._comments_state, notify=storeChanged)

    @Property("QObject*", constant=True)
    def commentRows(self):
        return self.comments

    @Slot()
    def loadStore(self):
        item = self.item
        self._store = {"state": "loading"}
        self.storeChanged.emit()

        def done(data, error):
            if self.item is not item:
                return
            if error:
                self._store = {"state": "error", "error": str(error)}
            else:
                self._store = {"state": "ready", "rating": tr("Rating: {score}/100").format(score=f"{data['score']:g}")
                               if data["score"] is not None else tr("No rating available"),
                               "version": " · ".join(p for p in (data["version"], day(data["changed"])) if p),
                               "changelog": data["changelog"] or tr("The author has not supplied a changelog.")}
            self.storeChanged.emit()
        net.run_async(self.browse.source.fetch_details, done, item.id)

    @Slot()
    def loadComments(self):
        if self._comments_state == "loading":
            return
        item, page = self.item, self._comment_page
        self._comments_state = "loading"
        self.storeChanged.emit()

        def done(result, error):
            if self.item is not item:
                return
            if error:
                self._comments_state = "error"
            else:
                records, more = result
                seen = {r["key"] for r in self.comments.rows}
                rows = []
                for r in records:
                    key = str(r["id"] or (r["author"], r["date"], r["text"]))
                    if key not in seen:
                        seen.add(key)
                        rows.append({"key": key, "title": r["author"] + (" · " + r["subject"] if r["subject"] else ""),
                                     "text": r["text"], "date": day(r["date"]), "reply": bool(r["depth"])})
                self.comments.extend(rows)
                self._comment_page += 1
                self._comments_state = "more" if more else ("done" if self.comments.rows else "empty")
            self.storeChanged.emit()
        net.run_async(self.browse.source.fetch_comments, done, item.id, page)

    @Slot(str)
    def install(self, name):
        """Install everything the store suggests, or the named file; reinstalls over an installed item."""
        browse, item = self.browse, self.item
        download = next((d for d in item.downloads if d.name == name), None) if name else None
        if browse.store.is_installed(item.key):
            browse.uninstall_then(item.key, lambda: browse.start_install(item, download))
        else:
            browse.start_install(item, download)

    @Slot()
    def installAndApply(self):
        self.browse.start_install(self.item, apply=True)

    @Slot()
    def uninstall(self):
        self.browse.uninstall(self.item.key)

    def _record(self):
        return self.browse.store.items[self.item.key]["files"][0]

    @Slot()
    def setLockScreen(self):
        self.app.library.lock_record(self._record())

    @Slot()
    def useForLogin(self):
        self.app.useForLogin(self._record()["light"])
