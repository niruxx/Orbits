"""The Qt interface: models, controllers and every QML page, without network, desktop or session bus."""
from io import BytesIO
import json
import os
from pathlib import Path
import time
import unittest
from unittest.mock import patch
import urllib.error

os.environ.setdefault("QT_QUICK_BACKEND", "software")
try:
    import PySide6.QtQuick  # noqa: F401
except ImportError as error:
    raise unittest.SkipTest("PySide6 is not installed") from error

from PySide6.QtCore import QEvent, QMetaObject, QObject, QPoint, QPointF, Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QAccessible, QColor, QKeyEvent, QMouseEvent
from PySide6.QtQml import QQmlComponent

from orbits import net
from orbits.config import CONFIG_DIR, THUMB_CACHE, settings
from orbits.qt import app as application, core

ISOLATED = "orbits-test" in str(CONFIG_DIR)
QML = application.QML


def png(size, box=None):
    from PIL import Image
    image = Image.new("RGBA", size, (0, 0, 0, 0) if box else (200, 10, 10, 255))
    if box:
        image.paste((10, 200, 10, 255), box)
    output = BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.model = core.RowModel(("title",))
        self.events = []
        self.model.modelReset.connect(lambda: self.events.append("reset"))
        self.model.rowsRemoved.connect(lambda *_: self.events.append("removed"))
        self.model.rowsInserted.connect(lambda *_: self.events.append("inserted"))
        self.model.dataChanged.connect(lambda *_: self.events.append("changed"))
        self.model.set_rows([{"key": k, "title": k} for k in "abc"])
        self.events.clear()

    def test_unchanged_order_updates_in_place(self):
        self.model.set_rows([{"key": k, "title": k.upper() if k == "b" else k} for k in "abc"])
        self.assertEqual(self.events, ["changed"])

    def test_removed_rows_do_not_reset_the_view(self):
        self.model.set_rows([{"key": k, "title": k} for k in "ac"])
        self.assertEqual(self.events, ["removed"])
        self.assertEqual([r["key"] for r in self.model.rows], ["a", "c"])

    def test_new_order_resets_and_pages_append(self):
        self.model.set_rows([{"key": k, "title": k} for k in "cab"])
        self.model.extend([{"key": "d", "title": "d"}])
        self.assertEqual(self.events, ["reset", "inserted"])
        self.assertEqual(self.model.get(99), {})


class HelperTests(unittest.TestCase):
    def test_transparent_bands_are_trimmed_but_small_artwork_is_kept(self):
        from PIL import Image
        with Image.open(BytesIO(core.trimmed(png((100, 100), (0, 20, 100, 80))))) as image:
            self.assertEqual(image.size, (100, 60))
        with Image.open(BytesIO(png((100, 100), (0, 20, 100, 80)))) as blended:
            blended.paste((10, 200, 10, 120), (0, 19, 100, 20))
            output = BytesIO()
            blended.save(output, "PNG")
        with Image.open(BytesIO(core.trimmed(output.getvalue()))) as image:
            self.assertEqual(image.size, (100, 60))
        small = png((100, 100), (40, 40, 60, 60))
        self.assertEqual(core.trimmed(small), small)

    def test_store_urls_with_spaces_are_escaped_once(self):
        self.assertEqual(net.quoted_url("https://e.org/a b.png?x=1&y=%20"), "https://e.org/a%20b.png?x=1&y=%20")

    def test_command_line_keeps_its_original_options(self):
        parsed = application.parse_arguments(["--search", "nord", "--quick-switcher"])
        self.assertEqual((parsed.search, parsed.quick_switcher, parsed.gtk), ("nord", True, False))
        self.assertEqual(application.parse_arguments(["--apply-look", "look:x"]).apply_look, "look:x")

    def test_refuses_to_run_as_root(self):
        with patch.object(application.os, "geteuid", lambda: 0), patch("sys.stderr"):
            self.assertEqual(application.main(["orbits"]), 1)

    def test_icons_used_by_the_interface_exist(self):
        import re
        from orbits.qt.icons import ICONS
        used = {item["icon"] for group in application.navigation() for item in group["items"]}
        for path in QML.rglob("*.qml"):
            used |= set(re.findall(r'(?:symbol|icon): "([a-z-]+)"', path.read_text()))
        self.assertEqual(used - set(ICONS), set())

    def test_window_buttons_follow_the_desktop(self):
        from orbits import desktop, kde
        layout = {"ButtonsOnLeft": "XM", "ButtonsOnRight": "HIA"}
        with patch.object(desktop, "detect", return_value="kde"), patch.object(kde, "read", lambda _f, _g, key, default: layout[key]):
            self.assertEqual(application.window_buttons(), {"left": ["close"], "right": ["minimize", "maximize"]})
            layout.update(ButtonsOnLeft="", ButtonsOnRight="")
            self.assertEqual(application.window_buttons(), {"left": [], "right": ["close"]})  # never without a way to close
        with patch.object(desktop, "detect", return_value="unknown"), patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "", "SWAYSOCK": ""}):
            self.assertEqual(application.window_buttons()["right"], ["minimize", "maximize", "close"])
            os.environ["XDG_CURRENT_DESKTOP"] = "sway"  # ignores minimizing and maximizing
            self.assertEqual(application.window_buttons(), {"left": [], "right": ["close"]})

    def test_every_component_is_listed_in_the_module(self):
        folder = QML / "Orbits/UI"
        listed = {line.split()[-1] for line in (folder / "qmldir").read_text().splitlines()[1:] if line.strip()}
        self.assertEqual(listed, {p.name for p in folder.glob("*.qml")})

    def test_colors_are_tokens_in_shared_components(self):
        import re
        for path in (QML / "Orbits/UI").glob("*.qml"):
            if path.name == "Theme.qml":
                continue
            fixed = set(re.findall(r'"(#[0-9a-fA-F]{6,8})"', path.read_text()))
            # White and near-black on top of photographs and danger buttons do not follow the theme.
            self.assertLessEqual(fixed, {"#ffffff", "#eeeff4", "#101116", "#cc101116", "#808080", "#000000"}, path.name)


@unittest.skipUnless(ISOLATED, "needs isolated XDG folders; use tests/run.sh")
class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.messages = []
        qInstallMessageHandler(lambda _kind, _context, text: cls.messages.append(text))

        def offline(*_args, **_kwargs):
            raise urllib.error.URLError("network disabled in tests")
        cls.network = patch.object(net, "_open", offline)
        cls.network.start()
        THUMB_CACHE.mkdir(parents=True, exist_ok=True)
        settings.set("welcome_done", True)
        settings.set("reduce_motion", True)
        cls.qt = application.QGuiApplication.instance() or application.create_application(["orbits"])
        cls.timer = application.share_main_loop(cls.qt)
        cls.app = application.App(None)
        cls.handler = application.Handler(cls.qt, cls.app)
        cls.handler.show(False)
        cls.window = cls.app.window
        cls.window.resize(1280, 860)

    @classmethod
    def tearDownClass(cls):
        cls.handler.close()
        cls.app.close()
        cls.network.stop()
        qInstallMessageHandler(None)

    def spin(self, seconds=.15, until=None):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not (until and until()):
            self.qt.processEvents()
            time.sleep(.003)

    def key(self, key, modifiers=Qt.KeyboardModifier.NoModifier):
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            self.qt.sendEvent(self.window, QKeyEvent(kind, key, modifiers))
        self.spin(.1)

    def click(self, x, y):
        point = QPointF(x, y)
        for kind, held in ((QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton), (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)):
            self.qt.sendEvent(self.window, QMouseEvent(kind, point, point, Qt.MouseButton.LeftButton, held, Qt.KeyboardModifier.NoModifier))
        self.spin(.1)

    def items(self, name, hidden=False):
        """Visible items of a component; with `hidden`, also those hidden themselves inside a visible parent."""
        found, pending = [], [self.window.contentItem()]
        while pending:
            item = pending.pop()
            if hidden and not item.isVisible() and item.metaObject().className().startswith(name + "_QML"):
                found.append(item)
            if item.isVisible():
                if item.metaObject().className().startswith(name + "_QML"):
                    found.append(item)
                pending.extend(item.childItems())
        return found

    def warnings(self):
        ignore = ("propagateSizeHints", "This plugin does not support")
        out = [m for m in self.messages if not any(i in m for i in ignore)]
        self.messages.clear()
        return out

    def test_01_every_page_loads_without_warnings(self):
        for group in application.navigation():
            for item in group["items"]:
                with self.subTest(item["id"]):
                    self.app.navigate(item["id"])
                    self.spin(.2)
                    self.assertTrue(self.items(self.app.pageComponent(item["id"])))
                    self.assertEqual(self.warnings(), [])

    def test_02_pages_load_in_light_style_and_narrow_windows(self):
        settings.set("color_scheme", "light")
        self.app.appearanceChanged.emit()
        self.window.resize(420, 640)
        self.spin(.3)
        for page in ("home", "kde", "library", "my-fonts", "app-colors", "gdm", "settings"):
            self.app.navigate(page)
            self.spin(.1)
        self.assertEqual(self.items("Sidebar"), [])
        self.window.resize(1280, 860)
        settings.set("color_scheme", "system")
        self.app.appearanceChanged.emit()
        self.spin(.2)
        self.assertEqual(len(self.items("Sidebar")), 1)
        self.assertEqual(self.warnings(), [])

    def test_03_offline_store_reports_an_error_with_retry(self):
        self.app.navigate("wallhaven")
        browse = self.app.browse("wallhaven")
        self.spin(5, lambda: browse.state == "error")
        self.assertEqual(browse.state, "error")
        self.assertTrue(browse.error)

    def test_04_unknown_pages_are_ignored(self):
        self.app.navigate("library")
        self.app.navigate("../../etc")
        self.assertEqual(self.app.page, "library")

    def test_05_keyboard_shortcuts(self):
        self.app.navigate("library")
        self.spin()
        before = self.app.sidebarCollapsed
        self.key(Qt.Key.Key_F9)
        self.assertNotEqual(self.app.sidebarCollapsed, before)
        self.key(Qt.Key.Key_F9)
        self.key(Qt.Key.Key_Comma, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.app.page, "settings")

    def test_06_questions_return_the_chosen_answer_once(self):
        answers = []
        self.app.ask("Title", "Text", [("no", "No", ""), ("yes", "Yes", "danger")], answers.append)
        self.spin(.3)
        self.assertEqual(self.warnings(), [])
        identifier = self.app._next - 1
        self.app.answer(identifier, "yes")
        self.app.answer(identifier, "yes")
        self.assertEqual(answers, ["yes"])
        for popup in self.window.findChildren(QObject):
            if popup.metaObject().className().startswith("Questions"):
                popup.setProperty("visible", False)
        self.spin(.2)

    def test_07_imported_wallpaper_appears_and_opens(self):
        source = CONFIG_DIR.parent / "Red Square.png"
        source.write_bytes(png((64, 40)))
        library = self.app.library
        self.app.navigate("library")
        library.importFiles([QUrl.fromLocalFile(str(source)).toString()])
        self.spin(20, lambda: library.total)
        if not library.total:
            self.skipTest("the isolated image worker is unavailable here")
        key = library.model.rows[0]["key"]
        library.toggleFavorite(key)
        self.assertTrue(library.model.rows[0]["favorite"])
        library.open(key)
        self.spin(.3)
        self.assertTrue(self.items("Thumb"))
        self.assertEqual(self.warnings(), [])

    def test_08_secrets_are_not_visible_to_qml(self):
        settings.set("wallhaven_api_key", "SECRET-VALUE")
        try:
            page = self.app.settingsPage
            page.shown()
            self.assertNotIn("SECRET-VALUE", json.dumps([page.values, page.tabs], default=str))
        finally:
            settings.set("wallhaven_api_key", "")

    def test_09_accent_text_is_readable_for_any_custom_accent(self):
        component = QQmlComponent(self.handler.engine)
        component.setData(b"import QtQuick\nimport Orbits.UI\nItem { property color ink: Theme.accentInk; property color fill: Theme.accent; "
                          b"property color label: Theme.accentText; property color page: Theme.background }", QUrl())
        probe = component.create()
        settings.set("accent_mode", "custom")
        try:
            for color in ("#ffff00", "#101010", "#7a5fd0", "#ffffff", "#ff0000", "#808080"):
                settings.set("accent_custom", color)
                self.app.appearanceChanged.emit()
                self.spin(.05)
                self.assertGreaterEqual(self.app.contrast(probe.property("ink"), probe.property("fill")), 4.4, color)
                self.assertGreaterEqual(self.app.contrast(probe.property("label"), probe.property("page")), 4.4, color)
        finally:
            settings.set("accent_mode", "orbits")
            self.app.appearanceChanged.emit()
        self.assertEqual(QColor(probe.property("ink")).alpha(), 255)

    def test_10_header_leaves_room_for_the_window_buttons_and_stays_visible(self):
        self.app.navigate("settings")
        self.spin(.2)
        buttons = self.items("WindowButtons")[0]
        header, scroll = self.items("PageHeader")[0], self.items("PageScroll")[0]
        edge = buttons.mapToScene(QPointF(0, 0)).x()
        self.assertGreater(edge, 0)
        self.assertLessEqual(header.mapToScene(QPointF(header.property("room"), 0)).x(), edge)
        top = header.mapToScene(QPointF(0, 0)).y()
        scroll.setProperty("contentY", 120)
        self.spin(.1)
        self.assertEqual(header.mapToScene(QPointF(0, 0)).y(), top)
        scroll.setProperty("contentY", 0)
        self.assertEqual(self.warnings(), [])

    def test_11_addons_with_code_install_only_after_the_user_agrees(self):
        from orbits import themes
        for kind in (k for k in themes.ADDON_KINDS if themes.KINDS[k].code):
            page = self.app.themePage(kind)
            with self.subTest(kind), patch.object(self.app, "ask") as ask, patch.object(page.manager, "install") as install:
                page.installFile(QUrl.fromLocalFile("/tmp/example.zip").toString())
                ask.assert_called_once()
                install.assert_not_called()
                ask.call_args.args[3]("ok")
                self.assertIs(install.call_args.kwargs["consent"], True)

    def test_12_dismissing_a_question_never_counts_as_agreeing(self):
        answers = []
        self.app.ask("Install?", "Contains code", [("ok", "Install", "primary")], answers.append)
        self.spin(.3)
        self.key(Qt.Key.Key_Escape)
        self.spin(.3)
        self.assertEqual(answers, [])

    def unnamed(self, root):
        """Visible controls and dialogs a screen reader would announce without a name."""
        role = QAccessible.Role
        spoken = {role.Button, role.ButtonMenu, role.CheckBox, role.RadioButton, role.ComboBox, role.EditableText, role.Slider, role.SpinBox,
                  role.PageTab, role.List, role.ListItem, role.MenuItem, role.Link, role.Dialog}
        found, pending = [], [root]
        while pending:
            item = pending.pop()
            if not item.isVisible():
                continue
            pending.extend(item.childItems())
            interface = QAccessible.queryAccessibleInterface(item)
            if interface is None or not interface.isValid():
                continue
            if (interface.role() in spoken or item.property("activeFocusOnTab")) and not interface.text(QAccessible.Text.Name).strip():
                parents, parent = [], item
                while parent is not None and len(parents) < 5:
                    parents.append(parent.metaObject().className().split("_QML")[0])
                    parent = parent.parentItem()
                found.append(" < ".join(parents))
        return found

    def test_15_large_grids_stay_virtual_and_follow_the_keyboard(self):
        """Thousands of rows create only the cards near the viewport, before and after scrolling to the end."""
        seen = set()
        for page in (item["id"] for group in application.navigation() for item in group["items"]):
            self.app.navigate(page)
            self.spin(.1)
            for grid in self.items("CardGrid", hidden=True):  # an empty grid is hidden
                model = grid.property("model")
                if not isinstance(model, core.RowModel):
                    continue
                kind = (grid.property("itemWidth"), *sorted(bytes(name) for name in model.roleNames().values()))
                if kind in seen:
                    continue  # one page of each kind is enough
                before = [dict(row) for row in model.rows]
                sample = before[0] if before else {}
                with self.subTest(page):
                    try:
                        model.set_rows([{**sample, "key": f"row-{n}", "name": f"row-{n}", "title": f"Row {n}"} for n in range(5000)])
                        self.spin(.3)
                        columns = grid.property("columns")
                        limit = 200  # the viewport, a screen of cache on each side, and reused cards
                        self.assertLess(len(grid.property("contentItem").childItems()), limit)
                        grid.forceActiveFocus()
                        grid.setProperty("currentIndex", 0)
                        self.key(Qt.Key.Key_Down)
                        self.assertEqual(grid.property("currentIndex"), columns)
                        self.key(Qt.Key.Key_Right)
                        self.assertEqual(grid.property("currentIndex"), columns + 1)
                        for index in range(0, 5000, 250):
                            grid.setProperty("currentIndex", index)
                            self.spin(.01)
                        grid.setProperty("currentIndex", 4999)
                        self.spin(1, lambda: grid.property("contentY") + grid.height() >= 4999 // columns * grid.property("cellHeight"))
                        self.assertGreaterEqual(grid.property("contentY") + grid.height(), 4999 // columns * grid.property("cellHeight"))
                        self.assertLess(len(grid.property("contentItem").childItems()), limit)
                        seen.add(kind)
                    finally:
                        model.set_rows(before)
                        self.spin(.05)
        self.assertEqual({width for width, *_ in seen}, {196, 250, 320})  # wallpapers, themes, fonts
        self.assertGreaterEqual(len(seen), 4)

    def test_17_welcome_tour_moves_and_finishes(self):
        for reduced in (True, False):
            with self.subTest(reduce_motion=reduced):
                settings.set("reduce_motion", reduced)
                self.app.appearanceChanged.emit()
                self.app.welcomeRequested.emit()
                self.spin(.4)
                tour = next(i for i in self.items("AppButton") if i.property("kind") == "primary")
                while tour.metaObject().indexOfProperty("shownStep") < 0:
                    tour = tour.parentItem()
                for step in range(1, 7):
                    QMetaObject.invokeMethod(tour, "next")
                    self.spin(2, lambda: tour.property("shownStep") == step)
                    self.assertEqual(tour.property("shownStep"), step)
                self.key(Qt.Key.Key_Left)
                self.spin(2, lambda: tour.property("shownStep") == 5)
                self.assertEqual(tour.property("shownStep"), 5)
                QMetaObject.invokeMethod(tour, "next")
                QMetaObject.invokeMethod(tour, "next")
                self.spin(2, lambda: not any(i.property("text") == "Get Started" for i in self.items("AppButton")))
                self.assertFalse(any(i.property("text") == "Get Started" for i in self.items("AppButton")))
                self.assertEqual(self.warnings(), [])
        settings.set("reduce_motion", True)
        self.app.appearanceChanged.emit()

    def test_16_scrolled_cards_do_not_draw_over_the_header(self):
        self.app.navigate("library")
        self.spin(.3)
        model = self.app.library.model
        before = [dict(row) for row in model.rows]
        try:
            model.set_rows([{"key": str(n), "title": str(n), "subtitle": "", "image": "", "current": False, "favorite": False, "count": 1} for n in range(200)])
            self.spin(.5)
            grid = self.items("CardGrid")[0]
            top = int(grid.mapToScene(QPointF(0, 0)).y())
            header = self.window.grabWindow().copy(0, 0, self.window.width(), top)
            for offset in (150, 190, 215, 420):  # the last rows above the view are fully clipped at these positions
                grid.setProperty("contentY", offset)
                self.spin(.2)
                self.assertEqual(self.window.grabWindow().copy(0, 0, self.window.width(), top), header, offset)
        finally:
            model.set_rows(before)

    def test_13_every_control_has_a_name_for_screen_readers(self):
        for page in (item["id"] for group in application.navigation() for item in group["items"]):
            with self.subTest(page):
                self.app.navigate(page)
                self.spin(.15)
                self.assertEqual(self.unnamed(self.window.contentItem()), [])

    def test_14_every_control_in_a_sheet_has_a_name(self):
        for group in application.navigation():  # a page's sheets exist once it has been visited
            for item in group["items"]:
                self.app.navigate(item["id"])
                self.spin(.05)
        sheets, pending, seen = [], [self.window], []
        while pending:
            entry = pending.pop()
            if entry in seen:
                continue
            seen.append(entry)
            if entry.metaObject().indexOfProperty("preferredWidth") >= 0 and entry.metaObject().indexOfProperty("closePolicy") >= 0:
                sheets.append(entry)
            pending.extend(entry.children())
            pending.extend(entry.childItems() if hasattr(entry, "childItems") else [])
            if entry is self.window:
                pending.append(self.window.contentItem())
        opened = 0
        for sheet in sheets:
            # These show one item or question and have no title until they are given one; test_06 leaves an answered question.
            if not sheet.property("title") or sheet.metaObject().className().startswith("Questions"):
                continue
            with self.subTest(sheet.property("title")):
                if sheet.property("parent").window() is None:  # nested in a sheet that has never been opened
                    sheet.setProperty("parent", next(s.property("parent") for s in sheets if s.property("parent").window()))
                QMetaObject.invokeMethod(sheet, "open")
                content = sheet.property("contentItem")
                self.spin(2, content.isVisible)
                self.spin(.1)
                self.assertTrue(content.isVisible())
                self.assertEqual(self.unnamed(content.parentItem()), [])
                opened += 1
                QMetaObject.invokeMethod(sheet, "close")
                self.spin(.1)
        self.assertGreater(opened, 12)
        self.messages.clear()


if __name__ == "__main__":
    unittest.main()
