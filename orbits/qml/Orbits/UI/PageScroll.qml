import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

// A scrolling page body with a readable maximum width.
Flickable {
    id: flick
    default property alias content: column.data
    property int maximum: 940
    property alias spacing: column.spacing
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    contentHeight: column.implicitHeight + 48
    property Item header: null
    Component.onCompleted: { for (const child of column.children) if (child instanceof PageHeader) { child.pin = flick; header = child } }
    T.ScrollBar.vertical: Bar { topPadding: flick.header ? flick.header.height + Theme.pageTop + 12 : 2 }
    SmoothWheel { view: flick }
    ColumnLayout {
        id: column
        width: Math.min(flick.width - Theme.margin * 2, flick.maximum)
        x: Math.max(Theme.margin, (flick.width - width) / 2)
        spacing: 26
    }
}
