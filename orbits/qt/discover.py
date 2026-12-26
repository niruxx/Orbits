"""Home (discovery across the existing sources), global search and the quick switcher."""
from PySide6.QtCore import Property, Signal, Slot

from orbits import net, search
from orbits.config import DATA_DIR
from orbits.qt.browse import Browse
from orbits.qt.core import Controller, RowModel, tr
from orbits.qt.themes import ThemeBrowse
from orbits.sources import SOURCES

FILTERS = {"all": ("All", "grid"), "wallpaper": ("Wallpapers", "image"), "theme": ("Themes", "palette"), "icons": ("Icons", "icons"),
           "cursors": ("Cursors", "cursor")}
THEME_KINDS = ("plasma-global", "kwin-effects", "plasma-decorations", "plasma-widgets", "plasma-colors", "plasma-themes", "gtk", "shell", "icons", "cursors")


class HomePage(Controller):
    """Rows of the real catalogues. Nothing here is curated remotely: each row is a store's own listing."""
    changed = Signal()
    visibleChanged = Signal()

    def __init__(self, app):
        super().__init__(app)
        self._shown = []
        self.changed.connect(self._update_visible)
        self._filter, self._source, self._query, self._ready = "all", "", "", False
        self.sections = []

    def _build(self):
        from orbits.desktop import detect
        desktop = detect()
        for source in SOURCES:
            if source.id == "reddit":  # needs a personal token; its own page explains that
                continue
            browse = Browse(self.app, source, self.app.library.lib)
            self.sections.append({"id": source.id, "kind": "wallpaper", "title": tr(source.name), "page": source.id, "browse": browse})
        for kind in THEME_KINDS:
            if kind.startswith(("plasma-", "kwin-")) and desktop != "kde" or kind == "shell" and desktop != "gnome":
                continue
            page = self.app.themePage(kind)
            browse = ThemeBrowse(self.app, page.discover.source, page.manager, page, "theme")
            self.sections.append({"id": "theme-" + kind, "kind": kind if kind in ("icons", "cursors") else "theme",
                                  "title": page.title, "page": "theme-" + kind, "browse": browse})
        for section in self.sections:
            section["browse"].changed.connect(self.changed)

    @Slot()
    def shown(self):
        if not self._ready:
            self._ready = True
            self._build()
            self.changed.emit()

    filter = Property(str, lambda self: self._filter, notify=changed)
    source = Property(str, lambda self: self._source, notify=changed)
    query = Property(str, lambda self: self._query, notify=changed)

    @Property("QVariantList", constant=True)
    def filters(self):
        return [{"value": k, "label": tr(label), "icon": icon} for k, (label, icon) in FILTERS.items()]

    @Property("QVariantList", notify=changed)
    def sources(self):
        return [{"value": "", "label": tr("All Sources")}, *({"value": s["id"], "label": s["title"]} for s in self.sections)]

    def _visible(self):
        out = [s for s in self.sections if self._filter in ("all", s["kind"]) and self._source in ("", s["id"])]
        return [s for s in out if not self._query or s["browse"].source.supports_search]

    def _update_visible(self):
        ids = [s["id"] for s in self._visible()]
        if ids != self._shown:
            self._shown = ids
            self.visibleChanged.emit()

    @Property("QStringList", notify=visibleChanged)
    def visible(self):
        """Ids only, and only when they differ: the views keep their place while a section loads."""
        return self._shown

    @Slot(str, result="QVariantMap")
    def section(self, identifier):
        s = next(s for s in self.sections if s["id"] == identifier)
        return {"id": s["id"], "title": s["title"], "kind": s["kind"], "page": s["page"], "subtitle": tr(s["browse"].source.tagline)}

    @Slot(str, result="QObject*")
    def browse(self, identifier):
        return next((s["browse"] for s in self.sections if s["id"] == identifier), None)

    @Slot(str)
    def setFilter(self, value):
        self._filter, self._source = value, ""
        self.changed.emit()

    @Slot(str)
    def setSource(self, value):
        self._source = value
        self.changed.emit()

    @Slot(str)
    def setQuery(self, value):
        self._query = value.strip()
        for section in self.sections:
            if section["browse"].source.supports_search:
                section["browse"].setQuery(self._query)
        self.changed.emit()

    @Slot()
    def refresh(self):
        for section in self._visible():
            section["browse"].reload()

    @Property("QVariantList", notify=changed)
    def featured(self):
        """The newest daily photographs and the store's most downloaded wallpaper, once loaded."""
        out = []
        for identifier, reason in (("bing", "Photo of the day"), ("kde", "Most downloaded on the KDE Store"), ("nasa", "Astronomy picture of the day")):
            browse = next((s["browse"] for s in self.sections if s["id"] == identifier), None)
            if browse and browse.model.rows and not self._query:
                row = browse.model.rows[0]
                out.append({"source": identifier, "key": row["key"], "title": row["title"], "author": row["author"], "reason": tr(reason),
                            "image": browse.items[row["key"]].preview_url or row["image"], "installed": row["installed"], "busy": row["busy"]})
        return out


class SearchPage(Controller):
    """Installed items, across every collection."""
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.records, self.model, self._query = [], RowModel(("title", "subtitle", "symbol"), self), ""
        self.found = {}

    @Property("QObject*", constant=True)
    def rows(self):
        return self.model

    @Slot()
    def open(self):
        """Show the local index at once, then add system fonts and themes installed outside Orbits."""
        self.records = search.build_index(DATA_DIR)
        self.setQuery(self._query)

        def more():
            from orbits import themes
            from orbits.fonts import system_families
            fonts = {r["title"] for r in self.records if r["kind"] == "font"}
            out = [dict(id="font:system:" + f, kind="font", title=f, page="my-fonts", detail=tr("System Font"), key=f)
                   for f in system_families() if f not in fonts]
            managed = {r["key"] for r in self.records if r["kind"] == "theme"}
            for kind in themes.KINDS:
                out += [dict(id=f"theme:{kind}:{t.name}", kind="theme", title=t.display, page="theme-" + kind, detail=kind, key=t.name)
                        for t in themes.installed(kind) if t.meta.get("key") not in managed]
            return out

        def done(extra, error):
            if extra:
                self.records = self.records + extra
                self.setQuery(self._query)
        net.run_async(more, done)

    @Slot(str)
    def setQuery(self, query):
        self._query = query
        kinds = {"wallpaper": tr("Wallpaper"), "theme": tr("Theme"), "font": tr("Font"), "look": tr("Look")}
        icons = {"wallpaper": "image", "theme": "palette", "font": "font", "look": "looks"}
        self.found = {r["id"]: r for r in search.search(self.records, query)}
        self.model.set_rows([{"key": k, "title": r["title"], "symbol": icons[r["kind"]],
                              "subtitle": " · ".join(x for x in (kinds[r["kind"]], r.get("detail", "")) if x)} for k, r in self.found.items()])

    @Slot(str)
    def activate(self, key):
        if key in self.found:
            self.app.open_search_result(self.found[key])


class Switcher(Controller):
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        self._busy = False

    busy = Property(bool, lambda self: self._busy, notify=changed)

    @Property("QObject*", constant=True)
    def looks(self):
        return self.app.looks.rows

    @Property(bool, notify=changed)
    def rotation(self):
        from orbits.rotation import load_config
        return bool(load_config().get("enabled"))

    @Slot(bool)
    def setRotation(self, enabled):
        from orbits.rotation import configure, load_config

        def done(_result, error):
            if error:
                self.app.toast(str(error), 6)
            self.changed.emit()
        net.run_async(lambda: configure(dict(load_config(), enabled=enabled)), done)

    @Slot()
    def nextWallpaper(self):
        from orbits.rotation import rotate_once
        self._busy = True
        self.changed.emit()

        def done(_record, error):
            self._busy = False
            if error:
                self.app.toast(str(error), 6)
            self.changed.emit()
        net.run_async(rotate_once, done)

    @Slot(str)
    def applyLook(self, key):
        from orbits import looks
        look = self.app.looks._find(key)
        self.guard(lambda: looks.LookApplier(look, self.app.window_adapter, done=lambda notes: self.app.toast(
            tr("Look applied") + (" · " + "; ".join(notes) if notes else ""), 6)).start())
