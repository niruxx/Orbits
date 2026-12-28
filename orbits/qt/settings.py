"""Preferences: appearance, downloads, protection, sources and storage."""
from pathlib import Path
import re

from PySide6.QtCore import Property, Signal, Slot

from orbits import net
from orbits.config import CONFIG_DIR, DATA_DIR, THUMB_CACHE, WALLPAPER_DIR, cache_size, download_dir, settings, trim_cache
from orbits.library import get_library
from orbits.login.common import choices, row, section
from orbits.qt.browse import human_size
from orbits.qt.core import local_path, tr
from orbits.qt.login import Form
from orbits.themes import KINDS

MIN_RES = [("", "Any"), ("1280x720", "1280 × 720"), ("1920x1080", "1920 × 1080 (Full HD)"),
           ("2560x1440", "2560 × 1440 (QHD)"), ("3840x2160", "3840 × 2160 (4K)")]
TOP_RANGE = [("1d", "Day"), ("3d", "3 Days"), ("1w", "Week"), ("1M", "Month"), ("3M", "3 Months"), ("6M", "6 Months"), ("1y", "Year")]
SECRETS = ("wallhaven_api_key", "nasa_api_key", "reddit_token")


class SettingsPage(Form):
    publishersChanged = Signal()

    def __init__(self, app):
        super().__init__(app)
        self.status = {}
        self._rows = {}
        self._status_loaded = False

    # ---- description
    def _tabs(self):
        from orbits.desktop import detect, supports_lock_wallpaper
        button = lambda key, label, subtitle, action, text: row(key, "button", label, subtitle, action=action, button=text)
        pages = [(i["id"], i["title"]) for g in self.app.navigation for i in g["items"] if i["id"] not in ("settings", "system-check")]
        return [
            {"id": "general", "title": "General", "sections": [
                section("Appearance",
                        row("color_scheme", "choice", "Style", choices=choices({"default": "Follow System", "light": "Light", "dark": "Dark"})),
                        row("accent_mode", "choice", "Accent color", choices=choices({"orbits": "Orbits", "system": "Follow System", "custom": "Custom"})),
                        row("accent_custom", "color", "Custom accent", when={"accent_mode": ["custom"]}),
                        row("surface_mode", "choice", "Window colors", "“System” uses your Plasma color scheme or Qt palette",
                            choices=choices({"orbits": "Orbits", "system": "System"})),
                        row("reduce_motion", "switch", "Reduce motion")),
                section("Start", row("default_source", "choice", "Start page", "Shown when Orbits opens", choices=choices(pages)),
                        button("tour", "Welcome tour", "See what Orbits can do", "tour", "Show")),
                section("Library", row("register_in_gnome", "switch", "Show in GNOME Settings", "List installed wallpapers under Settings → Appearance")
                        if detect() == "gnome" else None,
                        row("apply_lockscreen_too", "switch", "Also set lock screen", "“Set as Wallpaper” updates the lock screen background too")
                        if supports_lock_wallpaper() else None)]},
            {"id": "downloads", "title": "Downloads", "sections": [
                section("Network", row("offline", "switch", "Offline mode", "Use cached catalogues without making network requests"),
                        subtitle="Cached catalogues and installed items remain available offline."),
                section("Location", row("download_dir", "folder", "Download location", default=str(WALLPAPER_DIR)),
                        subtitle="Where installed wallpapers are stored on disk.")]},
            {"id": "security", "title": "Protection", "sections": [
                section("Malware protection",
                        row("status:protection", "status", "Status", action="protection"),
                        row("malware_scan", "switch", "Scan downloads for malware",
                            "Require a successful local ClamAV scan before installation. Requires clamscan and virus definitions. No files are uploaded."),
                        row("malware_auto_update", "switch", "Automatically update virus definitions",
                            "Check for updates before scanning, at most once a day. Requires freshclam and a connection. Does not change system ClamAV services."),
                        button("status:definitions", "Virus definitions", "Download definitions for Orbits without administrator access", "definitions", "Update Now"),
                        button("status:rescan", "Scan existing appearance assets",
                               "Scan user wallpapers, fonts, themes and Looks with ClamAV. Includes assets installed outside Orbits; system assets and symlink targets are excluded.",
                               "rescan", "Scan")),
                section("Integrity",
                        button("status:integrity", "Installed file integrity", "Compare managed appearance files with their recorded SHA-256 hashes", "integrity", "Check"),
                        button("status:legacy", "Older managed assets",
                               "Validate files before recording their first integrity baseline. Existing baselines are never replaced; publisher identity remains unverified.",
                               "legacy", "Validate")),
                section("Trusted publishers",
                        row("require_publisher", "switch", "Require verified publishers for new installs",
                            "Reject unsigned downloads and imports. Most community stores do not currently provide signatures."),
                        row("publishers", "publishers", ""),
                        subtitle="Only add keys obtained through an independently trusted channel. A signature authenticates its publisher, not harmlessness. Hostnames must publish a .minisig beside each download.")]},
            {"id": "sources", "title": "Sources", "sections": [
                section("KDE Store", row("kde_page_size", "choice", "Results per page", choices=choices([(n, str(n)) for n in (12, 24, 48, 96)]))),
                section("Wallhaven", row("wallhaven_min_res", "choice", "Minimum resolution", "Hide wallpapers smaller than this", choices=choices(MIN_RES)),
                        row("wallhaven_top_range", "choice", "“Top” time range", choices=choices(TOP_RANGE)),
                        row("wallhaven_color", "color", "Color filter", optional=True),
                        row("wallhaven_api_key", "secret", "API key", "Optional")),
                section("Additional sources", row("nasa_api_key", "secret", "NASA API key", "Optional; defaults to DEMO_KEY"),
                        row("reddit_token", "secret", "Reddit OAuth access token", "Tokens expire; renew them here"),
                        subtitle="Changes take effect the next time a page is refreshed.")]},
            {"id": "storage", "title": "Storage", "sections": [
                section("Thumbnail cache", button("status:cache", "Cache size", "", "clear-cache", "Clear"),
                        row("thumb_cache_mb", "choice", "Maximum cache size", "Oldest previews are removed past this limit",
                            choices=choices({100: "100 MB", 300: "300 MB", 1000: "1 GB", 3000: "3 GB"})),
                        subtitle="Previews downloaded while browsing. Safe to clear."),
                section("Library", row("status:library", "status", "Installed wallpapers"))]},
        ]

    def _values(self):
        out = {key: settings.get(key) for key, r in self._rows.items() if not key.startswith("status:")}
        # Keys and tokens stay out of the interface; it only learns whether one is saved.
        out.update({key: bool(settings.get(key)) for key in SECRETS})
        out["wallhaven_color"] = "#" + settings.get("wallhaven_color") if settings.get("wallhaven_color") else ""
        out["download_dir"] = str(download_dir())
        out["publishers"] = self._publishers()
        return {**out, **{f"status:{k}": v for k, v in self.status.items()}}

    @Slot()
    def shown(self):
        self._show("cache", human_size(cache_size()))
        library = get_library()

        def size():
            return sum(f.stat().st_size for e in list(library.items.values()) for f in Path(e["dir"]).glob("*") if f.is_file())
        net.run_async(size, lambda total, error: self._show("library", tr('{value0} items · {value1}').format(
            value0=len(library.items), value1=human_size(total or 0))))
        if not self._status_loaded:
            self._status_loaded = True
            self.trigger("protection")

    def _show(self, name, text, busy=False):
        self.status[name], self.status[name + ".busy"] = text, busy
        self.valuesChanged.emit()

    # ---- changes
    def _set(self, key, value):
        if key == "download_dir":
            self._set_dir(Path(local_path(value)))
            return
        if key == "wallhaven_color":
            if value and not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                raise ValueError(tr("Use a six-digit hex color"))
            value = value.lstrip("#")
        if key in SECRETS:
            value = str(value).strip()
        if key not in self._rows or key == "publishers" or key.startswith("status:"):
            raise KeyError(key)
        settings.set(key, value)
        if key in ("color_scheme", "accent_mode", "accent_custom", "surface_mode", "reduce_motion"):
            self.app.appearanceChanged.emit()
        elif key == "offline":
            self.app.offline_changed()
        elif key == "register_in_gnome":
            get_library().refresh_gnome_registration()
        elif key == "thumb_cache_mb":
            trim_cache()
            self._show("cache", human_size(cache_size()))
        elif key.startswith("malware"):
            self.trigger("protection")

    def _set_dir(self, new):
        old, library = download_dir(), get_library()
        if new == old:
            return
        settings.set("download_dir", "" if new == WALLPAPER_DIR else str(new))
        if not library.items:
            return

        def move(_answer):
            ok, count = self.guard(library.relocate, download_dir())
            if ok:
                self.app.toast(tr('Moved {value0} wallpapers').format(value0=count))
        self.app.ask(tr("Move Existing Wallpapers?"),
                     tr('{value0} installed wallpapers are in\n{value1}\n\nMove them to the new location, or leave them where they are?').format(value0=len(library.items), value1=old),
                     [("ok", tr("Move"), "primary")], move, tr("Leave Them"))

    # ---- actions with a live status
    def _run(self, name, message, work, after=None):
        if self.status.get(name + ".busy"):
            return
        self._show(name, message, True)

        def done(result, error):
            self._show(name, str(error) if error else tr(str(result)))
            if after:
                after()
        net.run_async(work, done)

    @staticmethod
    def _roots():
        from orbits.fonts import USER_FONT_DIR
        from orbits.looks import LOOKS_DIR
        return sorted({download_dir(), USER_FONT_DIR, LOOKS_DIR, *(k.user_dir for k in KINDS.values() if k.user_dir)})

    @Slot(str)
    def trigger(self, action):
        from orbits import security
        if action == "tour":
            self.app.welcomeRequested.emit()
        elif action == "protection":
            self._run("protection", tr("Checking protection status…"), lambda: security.definition_status(DATA_DIR / "clamav", settings))
        elif action == "definitions":
            offline = bool(settings.get("offline"))
            self._run("definitions", tr("Updating virus definitions…"), lambda: security.update_definitions(DATA_DIR / "clamav", offline=offline),
                      lambda: self.trigger("protection"))
        elif action == "rescan":
            roots = self._roots()
            self._run("rescan", tr("Scanning existing appearance assets…"), lambda: security.rescan_assets(roots))
        elif action == "integrity":
            from orbits.integrity import audit_roots
            roots = self._roots()
            self._run("integrity", tr("Checking installed file hashes…"), lambda: audit_roots(roots))
        elif action == "legacy":
            from orbits.legacy_safety import revalidate
            jobs = self._legacy_jobs()
            self._run("legacy", tr("Validating older managed assets…"), lambda: revalidate(jobs))
        elif action == "clear-cache":
            for file in THUMB_CACHE.iterdir():
                if file.is_file():
                    file.unlink(missing_ok=True)
            self._show("cache", human_size(cache_size()))
            self.app.toast(tr("Thumbnail cache cleared"))

    @staticmethod
    def _legacy_jobs():
        from orbits import themes
        from orbits.fonts import get_font_library
        from orbits.looks import get_store
        jobs = [("wallpaper", e["dir"]) for e in get_library().items.values()]
        jobs += [("font", e["dir"]) for e in get_font_library().items.values() if e.get("scope") == "user"]
        jobs += [("look", look["_dir"]) for look in get_store().looks()]
        for kind in KINDS:
            jobs += [(kind, str(t.path)) for t in themes.installed(kind) if t.managed and t.scope == "user"]
        return list(dict.fromkeys(jobs))

    # ---- publishers
    def _publishers(self):
        from orbits.publishers import keys
        ok, records = self.guard(keys, CONFIG_DIR)
        return [{"name": r["name"], "host": r["host"], "key": r["key"]} for r in records] if ok else []

    @Slot(str, str, str, result=bool)
    def addPublisher(self, host, name, key):
        from orbits.publishers import keys, save_keys

        def add():
            record, records = {"host": host.strip().lower(), "name": name.strip(), "key": key.strip()}, keys(CONFIG_DIR)
            if any(r["host"] == record["host"] and r["key"] == record["key"] for r in records):
                raise ValueError(tr("This publisher key is already trusted"))
            save_keys(CONFIG_DIR, records + [record])
        ok, _ = self.guard(add)
        self.valuesChanged.emit()
        return ok

    @Slot(str)
    def removePublisher(self, key):
        from orbits.publishers import keys, save_keys
        self.guard(lambda: save_keys(CONFIG_DIR, [r for r in keys(CONFIG_DIR) if r["key"] != key]))
        self.valuesChanged.emit()


class SystemCheck(Form):
    changed = Signal()

    def __init__(self, app):
        super().__init__(app)
        self._state, self.checks, self._error = "idle", [], ""
        self._missing, self._installing = [], False

    state = Property(str, lambda self: self._state, notify=changed)
    error = Property(str, lambda self: self._error, notify=changed)
    missing = Property("QStringList", lambda self: self._missing, notify=changed)
    installing = Property(bool, lambda self: self._installing, notify=changed)
    problems = Property(int, lambda self: sum(not c.ok and c.level != "info" for c in self.checks), notify=changed)

    @Property("QVariantList", notify=changed)
    def groups(self):
        out = {}
        for c in self.checks:
            out.setdefault(c.area, []).append({"title": tr(c.title), "detail": tr(c.detail) if c.detail else "",
                                               "status": "ok" if c.ok else "info" if c.level == "info" else "warning"})
        return [{"title": tr(area), "rows": rows} for area, rows in out.items()]

    @Slot()
    def shown(self):
        from orbits import dependencies
        from orbits.system import run_checks
        if self._state == "loading":
            return
        self._state = "loading"
        self.changed.emit()

        def work():
            checks = run_checks()
            return checks, dependencies.missing(checks)

        def done(result, error):
            self.checks, self._missing = result or ([], [])
            self._error = str(error or "")
            self._state = "error" if error else "ready"
            self.changed.emit()
        net.run_async(work, done)

    @Slot()
    def installMissing(self):
        from orbits import dependencies
        names = list(self._missing)
        if not names or self._installing:
            return

        def done(_result, error):
            self._installing = False
            self.changed.emit()
            self.app.toast(str(error) if error else tr("Installed {names}").format(names=", ".join(names)), 6)
            self.shown()

        def go(_choice):
            self._installing = True
            self.changed.emit()
            net.run_async(lambda: dependencies.install(names), done)
        self.app.ask(tr("Install Missing Packages?"),
                     tr("Your package manager will install: {names}. This requires your password.").format(names=", ".join(names)),
                     [("ok", tr("Install"), "primary")], go)
