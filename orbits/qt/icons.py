"""Orbits' outline icons: 24×24 strokes, drawn in whatever color the interface asks for."""
from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer

P = '<path d="{}"/>'
C = '<circle cx="{}" cy="{}" r="{}"/>'
R = '<rect x="{}" y="{}" width="{}" height="{}" rx="{}"/>'
DOT = '<circle cx="{}" cy="{}" r="1.1" fill="currentColor" stroke="none"/>'


def _(*parts):
    return "".join(parts)


def p(d):
    return P.format(d)


ICONS = {
    "home": p("M4 10.8 12 4l8 6.800V19a1 1 0 0 1-1 1h-4.500v-6h-5v6H5a1 1 0 0 1-1-1z"),
    "bag": _(p("M5.500 8h13l1 12h-15z"), p("M9 10.500V7a3 3 0 0 1 6 0v3.500")),
    "image": _(R.format(3.5, 5, 17, 14, 2), C.format(8.7, 9.7, 1.5), p("m4 17 5-4.500 3.500 3 3.500-3.500 4.500 4.500")),
    "sun": _(C.format(12, 12, 3.8), p("M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M5.600 18.400 7 17M17 7l1.400-1.400")),
    "moon": p("M19.500 14.200A8 8 0 0 1 9.800 4.500a8 8 0 1 0 9.700 9.700z"),
    "planet": _(C.format(12, 12, 5), p("M16.400 9.500c2.900-.4 4.900-.1 5.200.8.5 1.400-3.500 3.900-8.900 5.600s-10.100 2-10.600.6c-.3-.9 1.200-2.300 3.700-3.700")),
    "globe": _(C.format(12, 12, 8.5), p("M3.500 12h17M12 3.500c2.500 2.500 3.500 5.300 3.500 8.500s-1 6-3.500 8.500c-2.500-2.500-3.500-5.300-3.500-8.500s1-6 3.500-8.500z")),
    "reddit": _(R.format(3.5, 9, 17, 10.5, 5.2), DOT.format(9, 13.4), DOT.format(15, 13.4), p("M9.300 16.300c1.700 1 3.700 1 5.400 0M12 9l1-4.500 3.500.8"), C.format(18, 5.6, 1.3)),
    "looks": _(R.format(3.5, 4.5, 17, 11.5, 2), p("M9 20h6M12 16v4")),
    "library": _(R.format(3.5, 7, 13.5, 12, 2), p("M7 4.500h11.500a2 2 0 0 1 2 2V15M4 16.500l3.500-3 2.500 2 2.500-2.500 4 4")),
    "updates": _(p("M19.500 12a7.500 7.500 0 0 1-13.200 4.900M4.500 12a7.500 7.500 0 0 1 13.200-4.900"), p("M18 3.500v4h-4M6 20.500v-4h4")),
    "download": _(p("M12 4v10.500M7.800 10.500 12 14.700l4.200-4.200"), p("M4.500 16.500V18a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-1.500")),
    "font": _(p("m4 18.500 5-13 5 13M5.700 14h6.600"), C.format(17.6, 15.6, 2.7), p("M20.300 12.900v5.600")),
    "code": p("m8.500 7.500-4.500 4.500 4.500 4.500M15.500 7.500l4.500 4.500-4.500 4.500M13.500 5l-3 14"),
    "type": p("M5 7.500V5h14v2.500M12 5v14M9 19h6"),
    "palette": _(p("M12 3.500a8.500 8.500 0 0 0 0 17c1.300 0 2-.9 2-1.900 0-1.200-.9-1.600-.9-2.600 0-.9.700-1.500 1.700-1.500h1.900a3.800 3.800 0 0 0 3.800-3.800c0-4-3.800-7.200-8.500-7.200z"),
                 DOT.format(8, 11), DOT.format(10.8, 7.4), DOT.format(15, 7.8)),
    "window": _(R.format(3.5, 4.5, 17, 15, 2), p("M3.500 9h17"), DOT.format(6.4, 6.8), DOT.format(9.2, 6.8)),
    "panel": _(R.format(3.5, 4.5, 17, 15, 2), p("M3.500 15.500h17M7 17.600h3")),
    "sound": _(p("M4 9.500v5h3.500l4.500 4v-13l-4.500 4z"), p("M15.500 9a4.200 4.200 0 0 1 0 6M18 6.500a7.800 7.800 0 0 1 0 11")),
    "terminal": _(R.format(3.5, 4.5, 17, 15, 2), p("m7.500 9.500 2.800 2.500-2.800 2.500M12.500 15h4")),
    "icons": _(R.format(4, 4, 6.5, 6.5, 1.6), R.format(13.5, 4, 6.5, 6.5, 1.6), R.format(4, 13.5, 6.5, 6.5, 1.6), R.format(13.5, 13.5, 6.5, 6.5, 1.6)),
    "cursor": p("m6 4 12.500 7.200-5.600 1.500-2.900 5z"),
    "power": _(p("M12 3.500v8"), p("M7.300 6.500a7.500 7.500 0 1 0 9.400 0")),
    "drop": _(p("M12 3.500c3.500 4 6 7 6 10.200a6 6 0 0 1-12 0c0-3.200 2.500-6.200 6-10.200z"), p("M9.200 14a2.900 2.900 0 0 0 2.600 2.900")),
    "disk": _(R.format(3.5, 6, 17, 12, 2), p("M3.500 13h17M7 15.600h3"), DOT.format(17, 15.6)),
    "user": _(C.format(12, 8.3, 3.8), p("M4.800 20c.7-3.800 3.500-6 7.200-6s6.500 2.200 7.200 6")),
    "lock": _(R.format(5, 10.5, 14, 9.5, 2), p("M8 10.500V8a4 4 0 0 1 8 0v2.500M12 14v2.500")),
    "settings": _(p("M4 7h9M17 7h3M4 17h3M11 17h9"), C.format(15, 7, 2), C.format(9, 17, 2)),
    "check-system": _(R.format(3.5, 4.5, 17, 11.5, 2), p("M9 20h6M12 16v4m-3-9.700 2.200 2.200L15.300 8.500")),
    "menu": p("M4.500 7h15M4.500 12h15M4.500 17h15"),
    "search": _(C.format(10.8, 10.8, 6.3), p("m15.500 15.500 4.500 4.500")),
    "refresh": _(p("M19.500 12a7.500 7.500 0 1 1-2.300-5.400"), p("M19.500 3.500v4h-4")),
    "grid": _(R.format(4, 4, 6.5, 6.5, 1.2), R.format(13.5, 4, 6.5, 6.5, 1.2), R.format(4, 13.5, 6.5, 6.5, 1.2), R.format(13.5, 13.5, 6.5, 6.5, 1.2)),
    "list": _(p("M9 6.500h11M9 12h11M9 17.500h11"), DOT.format(5, 6.5), DOT.format(5, 12), DOT.format(5, 17.5)),
    "more": _(DOT.format(12, 6), DOT.format(12, 12), DOT.format(12, 18)),
    "chevron-down": p("m6.500 9.500 5.500 5.500 5.500-5.500"),
    "chevron-right": p("m9.500 6.500 5.500 5.500-5.500 5.500"),
    "chevron-left": p("m14.500 6.500-5.500 5.500 5.500 5.500"),
    "close": p("m6.500 6.500 11 11M17.500 6.500l-11 11"),
    "check": p("m5 12.500 4.500 4.500L19 7.500"),
    "plus": p("M12 5v14M5 12h14"),
    "minus": p("M5 12h14"),
    "trash": _(p("M4.500 7h15M9.500 7V4.500h5V7M6.500 7l.8 13h9.400l.8-13"), p("M10.300 11v5.500M13.700 11v5.500")),
    "folder": p("M3.500 18V6.500a1.500 1.500 0 0 1 1.500-1.500h4.500l2 2.500H19A1.500 1.500 0 0 1 20.500 9v9a1.500 1.500 0 0 1-1.500 1.500H5A1.500 1.500 0 0 1 3.500 18z"),
    "file": _(p("M6 3.500h8l4 4V20.500H6z"), p("M14 3.500v4h4")),
    "star": p("m12 4 2.400 5.200 5.600.7-4.100 3.900 1.100 5.700-5-2.900-5 2.900 1.100-5.700L4 9.900l5.600-.7z"),
    "star-filled": '<path fill="currentColor" d="m12 4 2.400 5.200 5.600.7-4.100 3.900 1.100 5.700-5-2.900-5 2.900 1.100-5.700L4 9.900l5.600-.7z"/>',
    "external": _(p("M18 13.500V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5.500"), p("M14 4h6v6M20 4l-9 9")),
    "warning": _(p("M12 4 2.800 19.500h18.400z"), p("M12 10v4.500"), DOT.format(12, 17)),
    "info": _(C.format(12, 12, 8.5), p("M12 11v5.500"), DOT.format(12, 7.8)),
    "undo": _(p("M8.500 5 4 9.500 8.500 14"), p("M4 9.500h10a5 5 0 0 1 0 10h-3")),
    "play": p("M7.500 5v14l11-7z"),
    "pause": p("M8.500 5.500v13M15.500 5.500v13"),
    "clock": _(C.format(12, 12, 8.5), p("M12 7v5l3.500 2")),
    "edit": _(p("m4.500 19.500 1-4L16 5l3 3L8.500 18.500z"), p("m13.500 7.500 3 3")),
    "copy": _(R.format(8.5, 8.5, 11.5, 11.5, 2), p("M15.500 8.500V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7.500a2 2 0 0 0 2 2h2.500")),
    "save": _(p("M5 4.500h11.500l3 3V19.500H4.500V5z"), p("M8 4.500v4.500h7V4.500M8 19.500v-6h8v6")),
    "import": _(p("M12 14.500V4M7.800 8.200 12 4l4.200 4.200"), p("M4.500 16.500V18a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-1.500")),
    "share": _(C.format(6.5, 12, 2.3), C.format(17, 6, 2.3), C.format(17, 18, 2.3), p("m8.600 10.900 6.300-3.700M8.600 13.100l6.300 3.700")),
    "monitor": _(R.format(3.5, 4.5, 17, 11.5, 2), p("M9 20h6M12 16v4")),
    "shield": _(p("M12 3.500 5 6v5.500c0 4.300 2.900 7.200 7 9 4.100-1.800 7-4.700 7-9V6z"), p("m9 12 2.200 2.200 3.800-4")),
    "eye": _(p("M2.500 12c2.300-4 5.500-6 9.500-6s7.200 2 9.500 6c-2.300 4-5.500 6-9.500 6s-7.200-2-9.500-6z"), C.format(12, 12, 2.8)),
    "wand": _(p("m4.500 19.500 10-10M12.800 7.800l3.400 3.400"), p("M17.500 3.500v4M15.500 5.500h4M19 13v3M17.500 14.500h3M8 4.500v3M6.500 6h3")),
    "compare": _(R.format(3.5, 5, 17, 14, 2), p("M12 5v14")),
    "wifi": _(p("M3.500 9.500a12.500 12.500 0 0 1 17 0M6.500 13a8 8 0 0 1 11 0"), DOT.format(12, 17)),
    "wifi-off": _(p("M3.500 9.500a12.500 12.500 0 0 1 17 0M6.500 13a8 8 0 0 1 11 0M5 20 19 4"), DOT.format(12, 17)),
    "sparkles": _(p("M10 4.500 11.700 9 16 10.700 11.700 12.400 10 17 8.300 12.400 4 10.700 8.300 9z"), p("M17.500 14.500v5M15 17h5M17.800 4v3M16.300 5.500h3")),
    "stack": _(R.format(3.5, 8.5, 12, 11, 2), p("M7 5.500h10.500a3 3 0 0 1 3 3V16")),
    "heart": p("M12 19.500 5 12.600a4.300 4.300 0 0 1 6.100-6.100l.9.900.9-.9a4.300 4.300 0 0 1 6.100 6.100z"),
    "win-min": p("M7 12.500h10"),
    "win-max": R.format(7, 7, 10, 10, 1.6),
    "win-restore": _(R.format(6.5, 9.5, 8, 8, 1.4), p("M9.500 9.500V8A1.500 1.500 0 0 1 11 6.500h5A1.500 1.500 0 0 1 17.500 8v5a1.500 1.500 0 0 1-1.500 1.500h-1.500")),
    "keyboard": _(R.format(3, 6.5, 18, 11, 2), p("M8 14.500h8"), DOT.format(7, 10.5), DOT.format(10.3, 10.5), DOT.format(13.700, 10.5), DOT.format(17, 10.5)),
}


def render(name, color, size):
    body = ICONS.get(name, ICONS["info"])
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.6" '
           f'stroke-linecap="round" stroke-linejoin="round">{body.replace("currentColor", color)}</svg>')
    pixmap = QPixmap(QSize(size, size))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap


class IconProvider(QQuickImageProvider):
    """image://icon/<name>/<rrggbb>"""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, identifier, size, requested):
        name, _slash, color = identifier.partition("/")
        value = QColor("#" + color) if QColor.isValidColorName("#" + color) else QColor("#808080")
        side = max(requested.width(), requested.height())
        side = min(side, 512) if side > 0 else 24
        size.setWidth(side)
        size.setHeight(side)
        return render(name, value.name(), side)
