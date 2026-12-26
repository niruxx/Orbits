"""Font catalogues, installed fonts, the inspector, comparison and fontconfig rules."""
from pathlib import Path
import subprocess

from PySide6.QtCore import Property, Signal, Slot
from PySide6.QtGui import QFont, QGuiApplication

from orbits import font_tools, net
from orbits.fonts import USER_FONT_DIR, get_font_library, system_families
from orbits.privileged import run_helper
from orbits.qt.browse import Browse
from orbits.qt.core import Controller, RowModel, local_path, store_fonts, tr

SAMPLES = {"monospace": 'fn main() { println!("0O 1lI {}"); }', "handwriting": "Dear friend, wish you were here",
           "display": "Bold ideas, big letters", "serif": "The quick brown fox jumps over the lazy dog"}
DEFAULT_SAMPLE = "The quick brown fox jumps over the lazy dog"
ROLES = [("interface", "Interface"), ("document", "Documents"), ("monospace", "Monospace")]
SCOPES = {"user": "Just you", "system": "All users", "both": "You and all users"}


def is_system_wide(family):
    """True if fontconfig finds this family outside the home folder, where a login screen can read it."""
    try:
        out = subprocess.run(["fc-list", family, "file"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return any(line.strip() and not line.startswith(str(Path.home())) for line in out.splitlines())


class FontBrowse(Browse):
    fields = ("title", "author", "sample", "fontKey", "installed", "busy", "progress")
    detailRequested = Signal(str)

    def __init__(self, app, source):
        super().__init__(app, source, get_font_library(), "font")

    def _visible(self, item):
        return not self._hide_installed or not self.store.is_installed(item.key)

    def _row(self, item):
        store_fonts[item.key] = item
        busy = item.key in self.store.busy
        return {"key": item.key, "title": item.family, "author": " · ".join(x for x in (item.subtitle, item.license) if x),
                "sample": SAMPLES.get(item.category, DEFAULT_SAMPLE), "fontKey": item.key if item.preview_url else "",
                "installed": self.store.is_installed(item.key), "busy": busy,
                "progress": self.store.busy.get(item.key, 0.0) if busy else 0.0}

    def start_install(self, item, download=None, apply=False):
        if item is None or self.store.is_installed(item.key):
            return

        def done(entry, error):
            if error:
                self.app.toast(tr('Font install failed: {value0}').format(value0=error), 6)
            else:
                count = len(entry["families"])
                self.app.toast(tr("Installed “{name}”").format(name=entry["family"]) + (" · " + tr("{n} families").format(n=count) if count > 1 else ""))
        self.guard(self.store.install, item, done, lambda f: self.model.update(item.key, progress=f))

    def uninstall_then(self, key, after=None):
        if self.guard(self.store.uninstall_user, key)[0] and after:
            after()

    @Slot(str)
    def openDetail(self, key):
        self.detailRequested.emit(key)

    @Slot(str, result="QVariantMap")
    def detail(self, key):
        item = self.items.get(key)
        if item is None:
            return {}
        entry = self.store.items.get(key, {})
        return {"key": key, "family": item.family, "meta": " · ".join(x for x in (item.subtitle, item.license) if x),
                "sample": SAMPLES.get(item.category, DEFAULT_SAMPLE), "font": key if item.preview_url else "", "url": item.page_url or "",
                "families": entry.get("families", [])}


class FontsPage(Controller):
    changed = Signal()
    inspectRequested = Signal()
    inspected = Signal()
    compareReady = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.lib = get_font_library()
        self.iface = self.lib.iface
        self.installed = RowModel(("title", "subtitle", "path", "family", "fontEnabled", "actions"), self)
        self.families = RowModel(("title",), self)
        self._all, self._query, self._collection, self._loaded = [], "", "", False
        self._entry, self._metadata, self._generation, self._status, self._path = {}, None, 0, "", ""
        self.lib.connect("changed", lambda *_: self.reload())
        self.iface.connect("changed", lambda *_: self.changed.emit())
        self.reload()

    @Property("QObject*", constant=True)
    def installedRows(self):
        return self.installed

    @Property("QObject*", constant=True)
    def familyRows(self):
        return self.families

    total = Property(int, lambda self: len(self.lib.items), notify=changed)
    familyCount = Property(int, lambda self: len(self._all), notify=changed)
    collection = Property(str, lambda self: self._collection, notify=changed)
    collections = Property("QStringList", lambda self: self.lib.collections(), notify=changed)
    query = Property(str, lambda self: self._query, notify=changed)

    @Slot()
    def shown(self):
        if not self._loaded:
            self._loaded = True
            self.rescan()

    @Slot()
    def rescan(self):
        def done(families, error):
            if error:
                self.app.toast(str(error), 6)
                return
            self._all = families
            self._filter()
        net.run_async(system_families, done)

    def _filter(self):
        self.families.set_rows([{"key": f, "title": f} for f in self._all if self._query in f.lower()])
        self.changed.emit()

    @Slot(str)
    def setQuery(self, value):
        self._query = value.strip().lower()
        self._filter()

    @Slot(str)
    def setCollection(self, value):
        self._collection = value
        self.reload()

    def reload(self):
        if self._collection not in self.lib.collections():
            self._collection = ""
        rows = []
        for e in self.lib.sorted_items():
            if self._collection and self._collection not in e.get("collections", []):
                continue
            actions = [{"id": "inspect", "label": tr("Font Details & Glyphs…")}, {"id": "collections", "label": tr("Collections…")}]
            if e["scope"] == "user":
                actions.append({"id": "install-system", "label": tr("Install for All Users…")})
            if e["scope"] in ("system", "both"):
                actions.append({"id": "remove-system", "label": tr("Remove for All Users…")})
            actions.append({"id": "files", "label": tr("Show Files")})
            if e["scope"] in ("user", "both"):
                actions.append({"id": "uninstall", "label": tr("Uninstall"), "danger": True})
            count = len(e["files"])
            rows.append({"key": e["key"], "title": e["family"], "family": e["families"][0] if e["families"] else e["family"],
                         "path": e["files"][0] if e["files"] else "", "fontEnabled": e.get("enabled", True), "actions": actions,
                         "subtitle": " · ".join(x for x in (tr(SCOPES.get(e["scope"], e["scope"])), tr("{n} files").format(n=count) if count != 1 else tr("1 file"),
                                                            ", ".join(e["families"][:3]) if len(e["families"]) > 1 else "") if x)})
        self.installed.set_rows(rows)
        self.changed.emit()

    # ---- desktop fonts and rendering
    def _schema(self):
        return self.iface.get_property("settings-schema")

    @Property("QVariantList", notify=changed)
    def roles(self):
        return [{"id": role, "title": tr('{value0} Font').format(value0=tr(title)), "value": self.lib.current(role)}
                for role, title in ROLES if self._schema().has_key(self.lib.KEYS[role])]

    @Slot(str, QFont)
    def setRole(self, role, font):
        value = font_text(font)
        if value != self.lib.current(role):
            self.guard(self.iface.set_string, self.lib.KEYS[role], value)
        self.changed.emit()

    @Slot(str, result=QFont)
    def parse(self, value):
        return parse_font(value)

    @Property("QVariantList", notify=changed)
    def rendering(self):
        schema, out = self._schema(), []
        if schema.has_key("text-scaling-factor"):
            out.append({"key": "text-scaling-factor", "type": "spin", "label": tr("Text Scaling"), "min": 0.5, "max": 3.0, "step": 0.05,
                        "decimals": 2, "value": self.iface.get_value("text-scaling-factor").unpack()})
        for key, title in (("font-antialiasing", "Antialiasing"), ("font-hinting", "Hinting")):
            if schema.has_key(key):
                kind, values = schema.get_key(key).get_range().unpack()
                if kind == "enum":
                    out.append({"key": key, "type": "choice", "label": tr(title), "value": self.iface.get_string(key),
                                "choices": [{"value": v, "label": tr(v.title())} for v in values]})
        return out

    @Slot(str, "QVariant")
    def setRendering(self, key, value):
        if key == "text-scaling-factor":
            from gi.repository import GLib
            self.guard(self.iface.set_value, key, GLib.Variant("d", float(value)))
        else:
            self.guard(self.iface.set_string, key, str(value))
        self.changed.emit()

    # ---- applying
    @Slot(str, str)
    def apply(self, family, role):
        roles = ["interface", "document"] if role == "everything" else [role]
        roles = [r for r in roles if self._schema().has_key(self.lib.KEYS[r])]
        for r in roles:
            if not self.guard(self.lib.apply, family, r)[0]:
                return
        title = tr("Interface and document fonts") if role == "everything" else tr("{role} font").format(role=tr(dict(ROLES)[role]))
        self.app.toast(tr('{value0} set to “{value1}”').format(value0=title, value1=family))
        self.changed.emit()

    @Slot(str, str)
    def useForLogin(self, family, key=""):
        entry = self.lib.items.get(key)

        def go():
            self.app.login.use_font(family)
            self.app.navigate("gdm")
            self.app.toast(tr("Font set for the login screen — press Apply to save"))
        if is_system_wide(family):
            go()
        elif entry is None:
            self.app.toast(tr("The login screen can only use fonts installed system-wide; this one is only in your home folder"), 6)
        else:
            self.app.ask(tr("Install System-Wide?"),
                         tr("The login screen runs as a separate user and can't see fonts in your home folder. Install “{value0}” for all users? This requires your password.").format(value0=family),
                         [("ok", tr("Install System-Wide"), "primary")], lambda _a: self._install_system(entry, go))

    def _install_system(self, entry, after=None):
        source = USER_FONT_DIR / entry["slug"]
        if not source.is_dir():
            self.app.toast(tr("Install the font for your user first"))
            return

        def done(ok, message):
            if ok:
                self.lib.mark_system(entry["key"], True)
            self.app.toast(tr('“{value0}” installed for all users').format(value0=entry["family"]) if ok else message, 6)
            if ok and after:
                after()
        run_helper(["font-install", str(source), entry["slug"]], done)

    def _remove_system(self, entry):
        def done(ok, message):
            if ok:
                self.lib.mark_system(entry["key"], False)
            self.app.toast(tr('Removed system-wide copy of “{value0}”').format(value0=entry["family"]) if ok else message, 6)
        run_helper(["font-remove", entry["slug"]], done, undo_callback=lambda: self.lib.mark_system(entry["key"], True))

    @Slot(str, bool)
    def setEnabled(self, key, enabled):
        if self.guard(self.lib.set_enabled, key, enabled)[0]:
            self.app.toast(tr("Font enabled") if enabled else tr("Font disabled for your user; files are retained"))
            self.rescan()
        self.reload()

    @Slot(str, result=str)
    def collectionsOf(self, key):
        return ", ".join(self.lib.items.get(key, {}).get("collections", []))

    @Slot(str, str)
    def saveCollections(self, key, names):
        self.guard(self.lib.set_collections, key, names.split(","))

    @Slot(str, str)
    def action(self, key, identifier):
        entry = self.lib.items.get(key)
        if entry is None:
            return
        if identifier == "inspect":
            self._inspect(entry)
        elif identifier == "install-system":
            self._install_system(entry)
        elif identifier == "remove-system":
            self._remove_system(entry)
        elif identifier == "files":
            self.app.openPath(entry["dir"])
        elif identifier == "uninstall":
            def go(_answer):
                if self.guard(self.lib.uninstall_user, key)[0]:
                    self.app.toast(tr('Uninstalled “{value0}”').format(value0=entry["family"]))
            self.app.ask(tr('Uninstall “{value0}”?').format(value0=entry["family"]), tr("Apps using this font will fall back to another one."),
                         [("ok", tr("Uninstall"), "danger")], go)

    @Slot("QVariantList")
    def importFiles(self, urls):
        paths = [p for p in map(local_path, urls) if p]
        if not paths:
            return
        self.app.toast(tr("Validating and installing fonts…"))

        def done(entry, error):
            self.app.toast(str(error) if error else tr("Installed {n} font families").format(n=len(entry["families"])), 6)
            if entry:
                self.rescan()
        self.guard(self.lib.import_files, paths, done)

    # ---- inspector
    @Slot(str)
    def inspectFamily(self, family):
        from orbits.fonts import family_file

        def done(path, error):
            if error:
                self.app.toast(str(error), 6)
            else:
                self._inspect({"family": family, "files": [path], "license": ""})
        net.run_async(family_file, done, family)

    def _inspect(self, entry):
        self._entry = entry
        self.inspectRequested.emit()
        self.loadFace(0, 0)

    @Slot(int, int)
    def loadFace(self, file, face):
        files = self._entry.get("files", [])
        if not 0 <= file < len(files):
            return
        self._generation += 1
        generation, path = self._generation, files[file]
        self._metadata, self._path, self._status = None, path, tr("Reading font tables…")
        self.inspected.emit()

        def done(metadata, error):
            if generation != self._generation:
                return
            if error:
                self._status = str(error)
            else:
                self._metadata = metadata
                self._status = " · ".join(filter(None, [metadata["full_name"], metadata["style"], metadata["version"],
                                                        tr("{n} glyphs").format(n=metadata["glyph_count"]),
                                                        tr("{n} characters").format(n=len(metadata["codepoints"])), metadata["designer"]]))
            self.inspected.emit()
        net.run_async(lambda: font_tools.inspect_font(path, face), done)

    @Property("QVariantMap", notify=inspected)
    def inspector(self):
        m = self._metadata or {}
        return {"family": self._entry.get("family", ""), "files": [Path(f).name for f in self._entry.get("files", [])], "path": self._path,
                "status": self._status, "ready": bool(m), "face": m.get("face", 0), "faces": m.get("face_count", 1),
                "axes": [{"tag": a["tag"], "name": a["name"], "min": a["min"], "max": a["max"], "value": a["default"]} for a in m.get("axes", [])],
                "features": m.get("features", [])[:100],
                "license": (m.get("license") or self._entry.get("license") or tr("No embedded license information"))
                + ("\n" + m["license_url"] if m.get("license_url") else "")}

    @Slot(str, int, result="QVariantMap")
    def glyphs(self, query, page):
        if not self._metadata:
            return {"rows": [], "total": 0, "page": 0, "more": False}
        records, total = font_tools.glyph_page(self._metadata["codepoints"], query, max(0, page))
        return {"rows": [{"character": r["character"], "name": f"U+{r['codepoint']:04X} · {r['name']}"} for r in records],
                "total": total, "page": page, "more": (page + 1) * 128 < total}

    @Slot(str)
    def copy(self, text):
        QGuiApplication.clipboard().setText(text)
        self.app.toast(tr("Copied “{character}”").format(character=text), 2)

    @Slot(str, "QVariantMap")
    def applyInspected(self, role, axes):
        if self._metadata:
            variations = ",".join(f"{tag}={float(value):g}" for tag, value in axes.items())
            if self.guard(self.lib.apply, self._metadata["family"], role, variations=variations)[0]:
                self.app.toast(tr("Font applied; axis settings are included"))

    # ---- comparison and rules
    @Slot(result="QVariantMap")
    def comparison(self):
        ok, families = self.guard(system_families)
        families = families if ok else []
        pairs = sorted(font_tools.suggest_pairings(families), key=lambda p: not p["installed"])
        return {"families": sorted(set(families) | {p[k] for p in pairs for k in ("heading", "body")}) or ["Sans"],
                "pairs": [{"heading": p["heading"], "body": p["body"], "installed": bool(p["installed"])} for p in pairs]}

    @Slot(result="QVariantMap")
    def rules(self):
        rules = self.lib.load_rules()
        return {"emoji": rules.get("emoji", ""), **{name: [{"family": f, "value": v} for f, v in rules.get(name, {}).items()]
                                                    for name in ("hinting", "substitutions")}}

    @Slot("QVariantMap", result=bool)
    def saveRules(self, data):
        def save():
            rules = {**self.lib.load_rules(), "emoji": data["emoji"].strip()}
            for name in ("hinting", "substitutions"):
                rules[name] = {font_tools.family_name(r["family"]): r["value"] if name == "hinting" else font_tools.family_name(r["value"])
                               for r in data[name]}
            self.lib.save_rules(rules)
        ok, _ = self.guard(save)
        if ok:
            self.app.toast(tr("Font preferences saved — restart apps to refresh font choices"), 6)
        return ok


def font_text(font):
    """A QFont as the "Family Bold 11" text used by desktop settings."""
    weight = {300: " Light", 500: " Medium", 600: " Semi-Bold", 700: " Bold"}.get(int(font.weight()), "")
    size = font.pointSizeF() if font.pointSizeF() > 0 else 11
    return f"{font.family()}{weight}{' Italic' if font.italic() else ''} {size:g}"


def parse_font(value):
    from orbits.kde import font_from_pango
    font = QFont()
    try:
        family, size, _px, _hint, weight, italic, *_rest = font_from_pango(value or "Sans 11").split(",")
    except ValueError:
        return font
    font.setFamily(family)
    font.setPointSizeF(max(1, float(size)))
    font.setWeight(QFont.Weight(int(weight)))
    font.setItalic(italic == "1")
    return font
