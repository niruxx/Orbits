"""Building blocks shared by every controller: row models, previews, and a base class."""
import hashlib
import os
from pathlib import Path
import tempfile
import threading

from PySide6.QtCore import (QAbstractListModel, QByteArray, QModelIndex, QObject, Property, Qt, QTimer, QUrl, Signal, Slot)

from orbits import net
from orbits.config import THUMB_CACHE
from orbits.i18n import _ as tr  # noqa: F401 (re-exported)


def file_url(path):
    return QUrl.fromLocalFile(str(path)).toString()


def local_path(url):
    """A path from QML: either a file URL or a plain path."""
    url = str(url)
    return QUrl(url).toLocalFile() if url.startswith("file:") else url


def plain(value):
    """A QML value as Python data; arrays and objects arrive as QJSValue."""
    return value.toVariant() if hasattr(value, "toVariant") else value


class RowModel(QAbstractListModel):
    """Rows of plain dictionaries with a fixed set of roles; `key` identifies a row."""
    countChanged = Signal()

    def __init__(self, fields, parent=None):
        super().__init__(parent)
        self.fields = ("key", *fields)
        self._roles = {Qt.ItemDataRole.UserRole + i: QByteArray(name.encode()) for i, name in enumerate(self.fields)}
        self.rows = []

    def roleNames(self):
        return self._roles

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self.rows):
            return None
        position = role - Qt.ItemDataRole.UserRole
        return self.rows[index.row()].get(self.fields[position]) if 0 <= position < len(self.fields) else None

    @Property(int, notify=countChanged)
    def count(self):
        return len(self.rows)

    @Slot(int, result="QVariantMap")
    def get(self, row):
        return dict(self.rows[row]) if 0 <= row < len(self.rows) else {}

    def set_rows(self, rows):
        """Replace the content. Unchanged keys in unchanged order update in place, keeping scroll and focus."""
        rows = list(rows)
        if [r["key"] for r in rows] == [r["key"] for r in self.rows]:
            for i, row in enumerate(rows):
                self._replace(i, row)
            return
        old, new = [r["key"] for r in self.rows], [r["key"] for r in rows]
        kept = set(new)
        if len(set(old) - kept) <= 8 and [k for k in old if k in kept] == new:  # a few rows left the list
            for i in range(len(old) - 1, -1, -1):
                if old[i] not in kept:
                    self.beginRemoveRows(QModelIndex(), i, i)
                    del self.rows[i]
                    self.endRemoveRows()
            for i, row in enumerate(rows):
                self._replace(i, row)
        else:
            self.beginResetModel()
            self.rows = rows
            self.endResetModel()
        self.countChanged.emit()

    def extend(self, rows):
        rows = list(rows)
        if rows:
            self.beginInsertRows(QModelIndex(), len(self.rows), len(self.rows) + len(rows) - 1)
            self.rows.extend(rows)
            self.endInsertRows()
            self.countChanged.emit()

    def _replace(self, i, row):
        changed = [role for role, name in self._roles.items()
                   if row.get(bytes(name).decode()) != self.rows[i].get(bytes(name).decode())]
        self.rows[i] = row
        if changed:
            self.dataChanged.emit(self.index(i), self.index(i), changed)

    def update(self, key, **changes):
        for i, row in enumerate(self.rows):
            if row["key"] == key:
                self._replace(i, {**row, **changes})
                return


class Controller(QObject):
    """Base for page controllers. `app` provides toasts, navigation and dialogs."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app

    def guard(self, function, *args, **kwargs):
        """Run a main-thread action; report a failure instead of raising into QML."""
        try:
            return True, function(*args, **kwargs)
        except Exception as error:  # noqa: BLE001 - every failure must reach the user
            self.app.toast(str(error) or type(error).__name__, 6)
            return False, None


def coalesced(owner, callback, delay=0):
    """A callable that runs callback once per burst of calls, on the main loop."""
    timer = QTimer(owner)
    timer.setSingleShot(True)
    timer.setInterval(delay)
    timer.timeout.connect(callback)
    return timer.start


# ---------------------------------------------------------------- previews
def _cached(name, make):
    """Store sanitized pixels under the shared, size-limited thumbnail cache."""
    target = THUMB_CACHE / name
    if target.is_file():
        try:
            os.utime(target)  # keep recently used previews when the cache is trimmed
        except OSError:
            pass
        return target
    data = make()
    with tempfile.NamedTemporaryFile(dir=THUMB_CACHE, delete=False) as stream:
        stream.write(data)
    os.replace(stream.name, target)
    return target


def trimmed(data):
    """Drop transparent bands, with their blended edge, that some stores add to make previews square."""
    from io import BytesIO
    from PIL import Image
    with Image.open(BytesIO(data)) as image:  # our own sanitized PNG
        box = image.getchannel("A").point(lambda a: 255 if a > 250 else 0).getbbox() if image.mode == "RGBA" else None
        if not box or box == (0, 0, *image.size) or (box[2] - box[0]) * (box[3] - box[1]) < image.width * image.height * .3:
            return data
        output = BytesIO()
        image.crop(box).save(output, "PNG")
        return output.getvalue()


def remote_preview(url, size):
    digest = hashlib.sha1(url.encode()).hexdigest()
    return _cached(f"{digest}-{size}.png", lambda: trimmed(net.cached_image(url, size=size)))


def local_preview(path, size):
    from orbits.image_safety import normalize_images
    path = Path(path)
    info = path.stat()
    digest = hashlib.sha1(f"{path}\0{info.st_mtime_ns}\0{info.st_size}".encode()).hexdigest()

    def make():
        with tempfile.TemporaryDirectory(prefix="orbits-preview-") as folder:
            return normalize_images(path, folder, size=size)[0].read_bytes()
    return _cached(f"{digest}-{size}.png", make)


def slideshow_frame(path):
    """The first image of a GNOME time-of-day background, or the path itself."""
    if Path(path).suffix.lower() != ".xml":
        return path
    from orbits.looks import preview_path
    return preview_path({"wallpaper": {"light": str(path)}}) or path


class Preview(QObject):
    """Turns an untrusted image into a safe local file that QML can load.

    source is "https://…", "local:/path" or "font:<json>". Decoding happens in the isolated worker used
    by the rest of Orbits; changing the source cancels queued work.
    """
    changed = Signal()
    sourceChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._source, self._size, self._url, self._status, self._error = "", 640, "", "empty", ""
        self._future, self._generation = None, 0
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(40)  # fast scrolling passes over many delegates
        self._timer.timeout.connect(self._start)

    @Property(str, notify=sourceChanged)
    def source(self):
        return self._source

    @source.setter
    def source(self, value):
        if value == self._source:
            return
        self._source = value
        self.sourceChanged.emit()
        self._schedule()

    @Property(int, notify=sourceChanged)
    def size(self):
        return self._size

    @size.setter
    def size(self, value):
        if value != self._size and 1 <= value <= 4096:
            self._size = value
            self.sourceChanged.emit()
            self._schedule()

    @Property(str, notify=changed)
    def url(self):
        return self._url

    @Property(str, notify=changed)
    def status(self):
        return self._status

    @Property(str, notify=changed)
    def error(self):
        return self._error

    def _set(self, url, status, error=""):
        self._url, self._status, self._error = url, status, error
        self.changed.emit()

    def _schedule(self):
        self._generation += 1
        if self._future is not None:
            self._future.cancel()
            self._future = None
        if not self._source:
            self._timer.stop()
            self._set("", "empty")
            return
        if not self._source.startswith("font:"):
            self._set("", "loading")  # fonts keep the previous sample while typing
        self._timer.start()

    def _start(self):
        source, size, generation = self._source, self._size, self._generation

        def work():
            if generation != self._generation:
                return None
            if source.startswith("local:"):
                return local_preview(slideshow_frame(source[6:]), size)
            if source.startswith("font:"):
                return font_preview(source[5:])
            if source.startswith("cursor:"):
                return cursor_preview(source[7:])
            if source.startswith("icon:"):
                index, folder = source[5:].split(":", 1)
                return icon_preview(folder, int(index), size)
            return remote_preview(source, size)

        def done(path, error):
            try:
                if generation != self._generation:
                    return
                if error or path is None:
                    self._set("", "error", str(error or ""))
                else:
                    self._set(file_url(path), "ready")
            except RuntimeError:
                pass  # the delegate was destroyed while its preview loaded
        self._future = net.run_preview(work, done)


store_fonts = {}  # catalogue key -> FontItem, for samples of fonts that are not installed


def font_preview(options):
    """A text sample drawn by the isolated font worker, tinted to the requested color.

    options: JSON with one of path, family or item (a catalogue key), plus text, size, color, face, variations, features.
    """
    import json
    from orbits.font_safety import render_font
    data = json.loads(options)
    color = data.pop("color", "")
    if item := data.pop("item", None):
        from orbits.fonts import preview_font_file
        path = preview_font_file(store_fonts[item])
    elif family := data.pop("family", None):
        from orbits.fonts import family_file
        path = family_file(family)
    else:
        path = data.pop("path")
    if not path:
        raise ValueError("No downloadable preview is available")
    path = Path(path)
    info = path.stat()
    digest = hashlib.sha1(f"font\0{path}\0{info.st_mtime_ns}\0{options}".encode()).hexdigest()
    return _cached(f"{digest}-font.png", lambda: tinted(render_font(path, **data), color))


def tinted(png, color):
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QColor, QImage, QPainter
    image = QImage.fromData(png).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    if image.isNull():
        raise ValueError("The font could not be drawn")
    painter = QPainter(image)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(image.rect(), QColor(color or "#808080"))
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


def cursor_preview(path):
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage
    from orbits.themes import xcursor_image
    path = Path(path)
    digest = hashlib.sha1(f"cursor\0{path}\0{path.stat().st_mtime_ns}".encode()).hexdigest()

    def make():
        decoded = xcursor_image(path, 48)
        if decoded is None or not (0 < decoded[0] <= 512 and 0 < decoded[1] <= 512):
            raise ValueError("No cursor image")
        width, height, pixels = decoded
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        QImage(pixels, width, height, width * 4, QImage.Format.Format_ARGB32_Premultiplied).save(buffer, "PNG")
        return bytes(buffer.data())
    return _cached(f"{digest}-cursor.png", make)


_icon_lock = threading.Lock()
_icon_samples = {}


def _svg_preview(path, size):
    from PySide6.QtCore import QBuffer, QByteArray
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    digest = hashlib.sha1(f"{path}\0{Path(path).stat().st_mtime_ns}".encode()).hexdigest()

    def make():
        renderer = QSvgRenderer(QByteArray(Path(path).read_bytes()))
        if not renderer.isValid():
            raise ValueError("No preview available")
        image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        renderer.render(painter)
        painter.end()
        output = QBuffer()
        output.open(QBuffer.OpenModeFlag.WriteOnly)
        image.save(output, "PNG")
        return bytes(output.data())
    return _cached(f"{digest}-{size}.png", make)


def icon_preview(folder, index, size):
    """The index-th raster sample of an icon theme; the bounded folder scan runs once per theme."""
    from orbits.qt.themes import ICON_SAMPLES
    from orbits.theme_preview import icon_samples, system_icon_samples
    with _icon_lock:
        if folder not in _icon_samples:
            found = system_icon_samples(folder, ICON_SAMPLES)
            _icon_samples[folder] = found or [p for p in icon_samples(folder, ICON_SAMPLES) if p]
    samples = _icon_samples[folder]
    if index >= len(samples):
        raise ValueError("No raster preview available")
    if Path(samples[index]).suffix == ".svg":
        return _svg_preview(samples[index], min(size, 128))
    return local_preview(samples[index], min(size, 128))
