"""The Qt application: startup, navigation, notifications and the object QML sees as `App`."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
import types

from gi.repository import Gio, GLib
from PySide6.QtCore import QAbstractEventDispatcher, QObject, Property, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QDesktopServices, QFont, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance, qmlRegisterType

from orbits import APP_ID, APP_NAME, VERSION, host
from orbits.config import DATA_DIR, PACKAGE_DIR, THUMB_CACHE, settings, trim_cache
from orbits.qt.core import Preview, file_url, plain, tr

QML = PACKAGE_DIR / "qml"
KIND_ICONS = {"gtk": "window", "gtk1": "window", "gtk2": "window", "shell": "panel", "icons": "icons", "cursors": "cursor", "plymouth": "power",
              "sounds": "sound", "terminal": "terminal", "plasma-colors": "palette", "plasma-themes": "panel", "plasma-global": "looks",
              "plasma-decorations": "window", "kwin-effects": "sparkles", "kwin-scripts": "code", "kwin-switchers": "stack", "plasma-splash": "play",
              "plasma-widgets": "icons", "plasma-wallpapers": "image"}
SOURCE_ICONS = {"kde": "bag", "wallhaven": "image", "bing": "sun", "nasa": "planet", "openverse": "globe", "reddit": "reddit"}
PLASMA_ORDER = ("plasma-global", "plasma-colors", "plasma-themes", "plasma-decorations", "kwin-effects", "kwin-scripts", "kwin-switchers",
                "plasma-splash", "plasma-widgets", "plasma-wallpapers")
THEME_ORDER = ("gtk", "gtk1", "gtk2", "shell", "sounds", "terminal", "icons", "cursors", "plymouth")


def navigation():
    from orbits.fonts import FONT_SOURCES
    from orbits.sources import SOURCES
    from orbits.themes import KINDS
    item = lambda id_, title, icon: {"id": id_, "title": tr(title), "icon": icon}
    from orbits.desktop import detect
    pages = lambda kinds: [item("theme-" + kind, KINDS[kind].title, KIND_ICONS.get(kind, "palette")) for kind in kinds]
    themes = {"title": tr("Themes"), "items": [*pages((*THEME_ORDER, *(k for k in KINDS if k not in THEME_ORDER + PLASMA_ORDER))),
                                               item("app-colors", "App Colors", "drop"), item("bootloader", "Bootloader Themes", "disk")]}
    plasma = {"title": tr("KDE Plasma"), "items": pages(PLASMA_ORDER)}
    return [
        {"title": tr("Discover"), "items": [item("home", "Home", "home")]},
        {"title": tr("Wallpapers"), "items": [item(s.id, s.name, SOURCE_ICONS.get(s.id, "image")) for s in SOURCES]},
        {"title": tr("Collection"), "items": [item("looks", "Looks", "looks"), item("library", "Library", "library"),
                                              item("updates", "Updates", "updates"), item("downloads", "Downloads", "download")]},
        {"title": tr("Fonts"), "items": [*(item(s.id, s.name, "code" if s.id == "nerd-fonts" else "font") for s in FONT_SOURCES),
                                         item("my-fonts", "My Fonts", "type")]},
        *((plasma, themes) if detect() == "kde" else (themes, plasma)),
        {"title": tr("System"), "items": [item("gdm", "Login Screen", "user"), item("lock-screen", "Lock Screen", "lock"),
                                          item("system-check", "System Check", "check-system")]},
        {"title": tr("Settings"), "items": [item("settings", "Settings", "settings")]},
    ]


def tiling():
    """Compositors that arrange windows themselves: they ignore maximizing and draw their own straight borders."""
    from orbits.desktop import detect
    names = os.environ.get("XDG_CURRENT_DESKTOP", "").lower().split(":")
    return detect() in ("niri", "hyprland") or "sway" in names or bool(os.environ.get("SWAYSOCK"))


def window_buttons():
    """Title bar buttons as the desktop arranges them: {"left": [...], "right": [...]}."""
    from orbits.desktop import detect
    desktop, left, right = detect(), [], ["minimize", "maximize", "close"]
    if desktop == "kde":
        from orbits import kde
        names = {"I": "minimize", "A": "maximize", "X": "close"}
        left, right = ([names[c] for c in kde.read("kwinrc", "org.kde.kdecoration2", key, default) if c in names]
                       for key, default in (("ButtonsOnLeft", "MS"), ("ButtonsOnRight", "HIAX")))
    elif desktop in ("gnome", "budgie", "cinnamon"):
        schema = "org.cinnamon.desktop.wm.preferences" if desktop == "cinnamon" else "org.gnome.desktop.wm.preferences"
        source = Gio.SettingsSchemaSource.get_default()
        if source is not None and source.lookup(schema, True):
            sides = (Gio.Settings.new(schema).get_string("button-layout") + ":").split(":")
            left, right = ([n for n in side.split(",") if n in ("minimize", "maximize", "close")] for side in sides[:2])
    elif tiling():
        right = ["close"]
    if "close" not in left + right:
        right.append("close")
    return {"left": left, "right": right}


class App(QObject):
    toastRequested = Signal(int, str, float, str)
    questionAsked = Signal(int, str, str, "QVariantList", str)
    rejectionReported = Signal(str, str)
    pageChanged = Signal()
    badgesChanged = Signal()
    appearanceChanged = Signal()
    offlineChanged = Signal()
    welcomeRequested = Signal()
    searchRequested = Signal(str)
    switcherRequested = Signal()
    raiseRequested = Signal()

    def __init__(self, service=None, parent=None):
        super().__init__(parent)
        self.service, self.window = service, None
        self._navigation = navigation()
        self._pages = {i["id"]: i for g in self._navigation for i in g["items"]}
        start = self._alias(settings.get("default_source"))
        self._page = start if start in self._pages else "kde"
        self._callbacks, self._next, self._themes, self._browse = {}, 1, {}, {}
        self._rejections, self._seen = [], []
        self._system_dark = False
        self._last_undo = None
        self.window_adapter = types.SimpleNamespace(toast=lambda text, timeout=3, **kw: self.toast(text, timeout), pages=_LoginPages(self))
        self._build()
        from orbits.undo import subscribe
        self._unsubscribe = subscribe(lambda record: self._on_main(lambda: self._offer_undo(record)))
        host.register(self)

    def _build(self):
        from orbits.library import get_library
        from orbits.fonts import get_font_library
        from orbits.qt.browse import Detail
        from orbits.qt.library import LibraryController, Transfers, WallpaperTools
        from orbits.updates import get_checker
        self.library = LibraryController(self)
        self.detail = Detail(self)
        self._tools, self._transfers = None, Transfers(self)
        self._WallpaperTools = WallpaperTools
        self._controllers = {}
        for store in (get_library(), get_font_library(), get_checker()):
            store.connect("changed", lambda *_: self.badgesChanged.emit())
        self._transfers.changed.connect(self.badgesChanged)

    @staticmethod
    def _on_main(function):
        if threading.current_thread() is threading.main_thread():
            function()
        else:
            GLib.idle_add(lambda: (function(), False)[1], priority=GLib.PRIORITY_DEFAULT)

    # ---- controllers, created when first used
    def _lazy(self, name, factory):
        if name not in self._controllers:
            self._controllers[name] = factory(self)
        return self._controllers[name]

    @Property("QObject*", constant=True)
    def libraryPage(self):
        return self.library

    @Property("QObject*", constant=True)
    def itemDetail(self):
        return self.detail

    @Property("QObject*", constant=True)
    def tools(self):
        return self._lazy("tools", self._WallpaperTools)

    @Property("QObject*", constant=True)
    def transfers(self):
        return self._transfers

    @property
    def fonts(self):
        from orbits.qt.fonts import FontsPage
        return self._lazy("fonts", FontsPage)

    @property
    def looks(self):
        from orbits.qt.looks import LooksPage
        return self._lazy("looks", LooksPage)

    @property
    def colors(self):
        from orbits.qt.colors import ColorsPage
        return self._lazy("colors", ColorsPage)

    @property
    def login(self):
        from orbits.qt.login import LoginPage
        return self._lazy("login", LoginPage)

    fontsPage = Property(QObject, lambda self: self.fonts, constant=True)
    looksPage = Property(QObject, lambda self: self.looks, constant=True)
    colorsPage = Property(QObject, lambda self: self.colors, constant=True)
    loginPage = Property(QObject, lambda self: self.login, constant=True)

    @Property("QObject*", constant=True)
    def lockPage(self):
        from orbits.qt.login import LockPage
        return self._lazy("lock", LockPage)

    @Property("QObject*", constant=True)
    def settingsPage(self):
        from orbits.qt.settings import SettingsPage
        return self._lazy("settings", SettingsPage)

    @Property("QObject*", constant=True)
    def systemCheck(self):
        from orbits.qt.settings import SystemCheck
        return self._lazy("check", SystemCheck)

    @Property("QObject*", constant=True)
    def homePage(self):
        from orbits.qt.discover import HomePage
        return self._lazy("home", HomePage)

    @Property("QObject*", constant=True)
    def search(self):
        from orbits.qt.discover import SearchPage
        return self._lazy("search", SearchPage)

    @Property("QObject*", constant=True)
    def switcher(self):
        from orbits.qt.discover import Switcher
        return self._lazy("switcher", Switcher)

    @Property("QObject*", constant=True)
    def bootPage(self):
        from orbits.qt.themes import BootPage
        return self._lazy("boot", BootPage)

    def themePage(self, kind):
        from orbits.qt.themes import ThemePage
        if kind not in self._themes:
            self._themes[kind] = ThemePage(self, kind)
        return self._themes[kind]

    @Slot(str, result="QObject*")
    def theme(self, page):
        return self.themePage(page.removeprefix("theme-"))

    @Slot(str, result="QObject*")
    def browse(self, page):
        if page not in self._browse:
            from orbits.fonts import FONT_SOURCES_BY_ID
            from orbits.qt.browse import Browse
            from orbits.qt.fonts import FontBrowse
            from orbits.sources import BY_ID
            self._browse[page] = FontBrowse(self, FONT_SOURCES_BY_ID[page]) if page in FONT_SOURCES_BY_ID else Browse(self, BY_ID[page], self.library.lib)
        return self._browse[page]

    # ---- navigation
    version = Property(str, lambda self: VERSION, constant=True)
    icon = Property(str, lambda self: file_url(icon_path()), constant=True)
    navigation = Property("QVariantList", lambda self: self._navigation, constant=True)
    page = Property(str, lambda self: self._page, notify=pageChanged)

    @Slot(str, result=str)
    def pageComponent(self, page):
        """The QML file that shows a page."""
        if page.startswith("theme-"):
            return "ThemesPage"
        from orbits.fonts import FONT_SOURCES_BY_ID
        from orbits.sources import BY_ID
        if page in BY_ID:
            return "BrowsePage"
        if page in FONT_SOURCES_BY_ID:
            return "FontBrowsePage"
        return {"home": "HomePage", "looks": "LooksPage", "library": "LibraryPage", "updates": "UpdatesPage", "downloads": "DownloadsPage",
                "my-fonts": "FontsPage", "app-colors": "ColorsPage", "bootloader": "BootPage", "gdm": "LoginPage", "lock-screen": "LockPage",
                "system-check": "SystemCheckPage", "settings": "SettingsPage"}[page]

    @staticmethod
    def _alias(page):
        """Page ids from earlier versions."""
        return {"plasma-global": "theme-plasma-global"}.get(page, page)

    @Slot(str)
    def navigate(self, page):
        page = self._alias(page)
        if page in self._pages:
            self._page = page
            self.pageChanged.emit()

    @Property("QVariantMap", notify=badgesChanged)
    def badges(self):
        from orbits.fonts import get_font_library
        from orbits.updates import get_checker
        return {k: v for k, v in {"library": len(self.library.lib.items), "my-fonts": len(get_font_library().items),
                                  "updates": len(get_checker().updates), "downloads": self._transfers.active}.items() if v}

    def open_search_result(self, record):
        self.navigate(record["page"])
        if record["kind"] == "wallpaper":
            self.library.open(record["key"])
        elif record["kind"] == "font":
            self.fonts.shown()
            self.fonts.setQuery(record["title"])
        elif record["kind"] == "look":
            look = next((k for k in self.looks.store.looks() if Path(k["_dir"]).name == record["key"]), None)
            if look:
                self.looks.applyRequested.emit(look["_dir"])
        elif record["kind"] == "theme":
            self.themePage(record["page"].removeprefix("theme-")).reveal(record)

    def useForLogin(self, path):
        self.login.set_background_image(path)
        self.navigate("gdm")

    # ---- messages
    def _visible(self):
        return self.window is not None and self.window.isVisible()

    def toast(self, text, seconds=3, button=None, action=None):
        def show():
            if not self._visible() and self.service is not None:
                self.service.notify("operation-result", APP_NAME, str(text))
                return
            identifier = self._next
            self._next += 1
            if button and action:
                self._callbacks[identifier] = action
            self.toastRequested.emit(identifier, str(text), seconds, button or "")
        self._on_main(show)

    @Slot(int)
    def toastAction(self, identifier):
        action = self._callbacks.pop(identifier, None)
        if action:
            action()

    @Slot(int)
    def toastClosed(self, identifier):
        self._callbacks.pop(identifier, None)

    def ask(self, title, text, buttons, callback, cancel=None):
        """buttons: (id, label, style). The callback receives the chosen id; cancelling calls nothing."""
        identifier = self._next
        self._next += 1
        self._callbacks[identifier] = callback
        self.questionAsked.emit(identifier, title, text, [{"id": i, "label": label, "style": style} for i, label, style in buttons],
                                cancel or (tr("Cancel") if buttons else tr("Close")))

    @Slot(int, str)
    def answer(self, identifier, choice):
        callback = self._callbacks.pop(identifier, None)
        if callback and choice:
            callback(choice)

    def notify_error(self, message):
        self.toast(message, 6)

    def notify_scan_rejection(self, error):
        """Keep scanner reasons visible, grouping simultaneous thumbnail rejections."""
        label = "".join(c for c in str(error.label or tr("Downloaded asset")) if c.isprintable())[:200]
        lines = [tr("File: {name}").format(name=label), str(error)]
        if error.cleanup_errors:
            lines.append(tr("Some files could not be deleted. Remove the listed paths manually."))
        elif error.cleanup_attempted:
            lines.append(tr("Orbits’ copies of the rejected download and its cache files were deleted."))
        else:
            lines.append(tr("Processing stopped. The original file was not deleted."))
        if error.source.startswith("file:"):
            lines.append(tr("Your original local file was kept. Remove it manually if needed."))
        title, message = tr("Blocked by Malware Protection"), "\n".join(lines)
        if not self._visible():
            if self.service is not None:
                self.service.notify("malware-rejection", title, message)
            return
        key = (error.source or label, error.reason)
        if key in self._seen:
            return
        self._seen = (self._seen + [key])[-100:]
        self._rejections = (self._rejections + [message])[-10:]
        self.rejectionReported.emit(title, "\n\n".join(self._rejections))

    @Slot()
    def rejectionsRead(self):
        self._rejections, self._seen = [], []

    # ---- undo
    def _offer_undo(self, record):
        def undo():
            try:
                if record.undo() is False:
                    return
            except Exception as error:  # noqa: BLE001
                self.toast(str(error), 6)
                return
            self._reload()
            self.toast(tr("Change undone"))
        self._last_undo = undo
        if self._visible():
            self.toast(tr(record.label), 10, tr("Undo"), undo)
        elif self.service is not None:
            self.service.offer_undo(tr(record.label))

    @Slot()
    def undoLast(self):
        if self._last_undo:
            self._last_undo()

    def _reload(self):
        self.library.refresh()
        for page in self._themes.values():
            page.reload()
        for name in ("looks", "colors", "fonts"):
            if name in self._controllers:
                self._controllers[name].reload()

    # ---- files and links
    @Slot(str)
    def openUrl(self, url):
        if url.startswith(("https://", "http://")):
            QDesktopServices.openUrl(QUrl(url))

    @Slot(str)
    def openPath(self, path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def show_in_files(self, path):
        def shown(bus, result):
            try:
                bus.call_finish(result)
            except GLib.Error:
                self.openPath(Path(path) if Path(path).is_dir() else Path(path).parent)
        try:
            Gio.bus_get_sync(Gio.BusType.SESSION, None).call(
                "org.freedesktop.FileManager1", "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1", "ShowItems",
                GLib.Variant("(ass)", ([Path(path).as_uri()], "")), None, Gio.DBusCallFlags.NONE, 4000, None, shown)
        except GLib.Error:
            self.openPath(Path(path).parent)

    # ---- appearance and settings used across the interface
    @Property("QVariantMap", notify=appearanceChanged)
    def appearance(self):
        return {k: settings.get(k) for k in ("color_scheme", "accent_mode", "accent_custom", "surface_mode", "reduce_motion")}

    @Property(str, notify=appearanceChanged)
    def desktopAccent(self):
        """The accent chosen in the desktop's settings, or "" to use the Qt palette."""
        try:
            from orbits.desktop import detect
            if detect() == "gnome":
                from orbits.gdm.model import ACCENT_HEX
                interface = Gio.Settings.new("org.gnome.desktop.interface")
                if interface.props.settings_schema.has_key("accent-color"):
                    return ACCENT_HEX.get(interface.get_string("accent-color"), "")
        except (GLib.Error, OSError, RuntimeError):
            pass
        return ""

    @property
    def systemDark(self):
        return self._system_dark

    @Slot(bool)
    def setSystemDark(self, dark):
        self._system_dark = dark

    offline = Property(bool, lambda self: bool(settings.get("offline")), notify=offlineChanged)

    def offline_changed(self):
        self.offlineChanged.emit()
        for browse in self._browse.values():
            browse._offline = bool(settings.get("offline"))
            browse.changed.emit()
        if settings.get("offline"):
            from orbits import downloads
            if downloads._manager:
                for job in list(downloads._manager.jobs.values()):
                    downloads._manager.pause(job)

    @Property(bool, constant=True)
    def sidebarCollapsed(self):
        return bool(settings.get("sidebar_collapsed"))

    @Slot(bool)
    def saveSidebar(self, collapsed):
        settings.set("sidebar_collapsed", collapsed)

    @Property("QVariantMap", constant=True)
    def windowSize(self):
        return {"width": settings.get("window_width"), "height": settings.get("window_height")}

    @Slot(int, int)
    def saveWindowSize(self, width, height):
        settings.data["window_width"], settings.data["window_height"] = width, height
        settings.save()

    @Property("QVariantMap", constant=True)
    def windowButtons(self):
        return window_buttons()

    @Property(bool, constant=True)
    def squareWindow(self):
        return tiling()

    @Property(bool, constant=True)
    def firstRun(self):
        return not settings.get("welcome_done")

    @Slot(str)
    def finishWelcome(self, page):
        settings.set("welcome_done", True)
        if page:
            self.navigate(page)
        self.check_updates()

    def check_updates(self):
        from orbits.updates import get_checker

        def found(updates):
            if updates:
                self.toast(tr("{n} updates available").format(n=len(updates)) if len(updates) != 1 else tr("1 update available"), 5,
                           tr("View"), lambda: self.navigate("updates"))
        get_checker().check_if_due(found)

    # ---- helpers for QML
    @Slot(str, result=str)
    def tr(self, text):
        return tr(text)

    @Slot(QFont, result=str)
    def fontText(self, font):
        from orbits.qt.fonts import font_text
        return font_text(font)

    @Slot(str, result=QFont)
    def parseFont(self, text):
        from orbits.qt.fonts import parse_font
        return parse_font(text)

    @Slot("QVariantMap", result=str)
    def fontSource(self, options):
        """The `source` of a Preview that shows a font sample."""
        options = {k: v for k, v in plain(options).items() if v not in (None, "")}
        for key in ("size", "face", "width"):
            if key in options:
                options[key] = int(options[key])
        return "font:" + json.dumps(options, sort_keys=True)

    @Slot(str, result=str)
    def fileName(self, path):
        return Path(path).name

    @Slot(QColor, QColor, result=float)
    def contrast(self, a, b):
        def light(c):
            return sum(w * (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4)
                       for w, v in zip((.2126, .7152, .0722), (c.redF(), c.greenF(), c.blueF())))
        x, y = sorted((light(a), light(b)))
        return (y + .05) / (x + .05)

    def close(self):
        """Stop background work; called once when the application quits."""
        from orbits import downloads
        from orbits.clamav import close as close_scanner
        from orbits.undo import clear
        if "login" in self._controllers:
            self.login.stopPreview()
        self._unsubscribe()
        if downloads._manager is not None:
            downloads._manager.close()
        close_scanner()
        clear()
        trim_cache()
        host.register(None)


class _LoginPages(dict):
    """What LookApplier looks up: the page that receives login settings."""

    def __init__(self, app):
        super().__init__()
        self.app = app

    def get(self, name, default=None):
        return self.app.login if name == "gdm" else default

    def __contains__(self, name):
        return name == "gdm"

    def __getitem__(self, name):
        if name != "gdm":
            raise KeyError(name)
        return self.app.login


def icon_path():
    local = PACKAGE_DIR.parent / f"data/icons/hicolor/scalable/apps/{APP_ID}.svg"
    if local.is_file():
        return local
    for base in (*GLib.get_system_data_dirs(), "/usr/share", "/usr/local/share"):
        path = Path(base) / f"icons/hicolor/scalable/apps/{APP_ID}.svg"
        if path.is_file():
            return path
    return local


def parse_arguments(arguments):
    parser = argparse.ArgumentParser(prog="orbits", description=tr("Personalize your Linux desktop"))
    parser.add_argument("--quick-switcher", action="store_true", help="open the compact Look and wallpaper switcher")
    parser.add_argument("--apply-look", metavar="ID", help="apply a saved Look, for example look:my-look")
    parser.add_argument("--search", metavar="TEXT", help="open global search with this text")
    parser.add_argument("--page", metavar="ID", help="open a page, for example library")
    parser.add_argument("--gtk", action="store_true", help="use the previous GTK interface")
    parser.add_argument("--version", action="version", version=f"Orbits {VERSION}")
    return parser.parse_args(arguments)


class Service(Gio.Application):
    """One running instance per session, commands from later launches, and desktop notifications."""

    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.handler = None
        action = Gio.SimpleAction.new("undo-last", None)
        action.connect("activate", lambda *_: self.handler and self.handler.app.undoLast())
        self.add_action(action)

    def do_command_line(self, command_line):
        try:
            arguments = parse_arguments(command_line.get_arguments()[1:])
        except SystemExit as error:
            return int(error.code or 0)
        return self.handler.run(arguments) if self.handler else 1

    def do_activate(self):
        if self.handler:
            self.handler.run(parse_arguments([]))

    def notify(self, identifier, title, text):
        notification = Gio.Notification.new(title)
        notification.set_body(text)
        self.send_notification(identifier, notification)

    def offer_undo(self, label):
        notification = Gio.Notification.new(label)
        notification.add_button(tr("Undo"), "app.undo-last")
        self.send_notification("undo", notification)
        GLib.timeout_add_seconds(30, lambda: (self.withdraw_notification("undo"), False)[1])


class Handler:
    """Turns launch arguments into actions on the running interface."""

    def __init__(self, qt, app):
        self.qt, self.app, self.engine, self._held = qt, app, None, 0

    def show(self, raise_window=True):
        if self.engine is None:
            self.engine = load(self.app)
            self.app.window = self.engine.rootObjects()[0] if self.engine.rootObjects() else None
            if self.app.window is None:
                raise RuntimeError("The interface could not be loaded")
            if not self.app.firstRun:
                self.app.check_updates()
        self.app.window.show()
        if raise_window:
            self.app.raiseRequested.emit()

    def close(self):
        """Remove the interface before the objects it is bound to."""
        if self.engine is not None:
            import shiboken6
            self.app.window = None
            shiboken6.delete(self.engine)
            self.engine = None

    def run(self, arguments):
        if arguments.apply_look:
            return self.apply_look(arguments.apply_look)
        self.show()
        if arguments.page:
            self.app.navigate(arguments.page)
        if arguments.quick_switcher:
            self.app.switcherRequested.emit()
        elif arguments.search is not None:
            self.app.searchRequested.emit(arguments.search)
        return 0

    def apply_look(self, identifier):
        """Works without a window. Login changes always need the editor."""
        from orbits import looks
        from orbits.search import resolve_look

        def finish():
            if not self.app._visible():
                QTimer.singleShot(500, self.qt.quit)  # let the notification leave first
        try:
            path = resolve_look(DATA_DIR, identifier)
            look = {**json.loads(path.read_text()), "_dir": str(path.parent)}

            def done(notes):
                self.app.toast(tr("Look applied") + (" · " + "; ".join(notes) if notes else ""), 6)
                finish()
            looks.LookApplier(look, self.app.window_adapter, done=done).start()
        except Exception as error:  # noqa: BLE001
            self.app.toast(str(error), 6)
            finish()
            return 1
        return 0


def register_types(app):
    qmlRegisterType(Preview, "Orbits.Backend", 1, 0, "Preview")
    qmlRegisterSingletonInstance(App, "Orbits.Backend", 1, 0, "App", app)


def load(app):
    from orbits.qt.icons import IconProvider
    register_types(app)
    engine = QQmlApplicationEngine()
    engine.setOutputWarningsToStandardError(True)
    engine.addImageProvider("icon", IconProvider())
    engine.addImportPath(str(QML))
    engine.load(QUrl.fromLocalFile(str(QML / "Main.qml")))
    return engine


def share_main_loop(qt):
    """Services report back through GLib's main context, which Qt runs itself when built with GLib support."""
    dispatcher = QAbstractEventDispatcher.instance()
    if dispatcher is not None and "Glib" in dispatcher.metaObject().className():
        return None
    timer, context = QTimer(qt), GLib.MainContext.default()

    def pump():
        for _ in range(50):
            if not context.iteration(False):
                break
    timer.timeout.connect(pump)
    timer.start(10)
    return timer


def create_application(arguments):
    from PySide6.QtQuickControls2 import QQuickStyle
    from PySide6.QtWidgets import QApplication
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    # QApplication rather than QGuiApplication: Plasma's native file and color dialogs are widgets.
    qt = QApplication(arguments)
    qt.setApplicationName(APP_NAME)
    qt.setApplicationVersion(VERSION)
    qt.setDesktopFileName(APP_ID)
    qt.setWindowIcon(QIcon.fromTheme(APP_ID, QIcon(str(icon_path()))))
    QQuickStyle.setStyle("Basic")
    return qt


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        print("Orbits must not run as root; it asks for authorization when a change needs it.", file=sys.stderr)
        return 1
    arguments = parse_arguments(argv[1:])
    THUMB_CACHE.mkdir(parents=True, exist_ok=True)
    service = Service()
    try:
        service.register(None)
        if service.get_is_remote():
            return service.run(argv)
    except GLib.Error:
        service = None  # no session bus: run standalone
    qt = create_application(argv[:1])
    timer = share_main_loop(qt)  # noqa: F841 - must stay referenced
    app = App(service)
    handler = Handler(qt, app)
    if service is not None:
        service.handler = handler
    if arguments.apply_look:
        qt.setQuitOnLastWindowClosed(False)
    import signal
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (qt.quit(), False)[1])
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: (qt.quit(), False)[1])
    outcome = {"code": 0}

    def start():
        try:
            outcome["code"] = handler.run(arguments)
        except Exception as error:  # noqa: BLE001
            print(f"orbits: {error}", file=sys.stderr)
            qt.exit(1)
    QTimer.singleShot(0, start)
    code = qt.exec()
    handler.close()
    app.close()
    return code or outcome["code"]
