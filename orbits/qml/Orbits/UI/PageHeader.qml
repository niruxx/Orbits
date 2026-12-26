import QtQuick
import QtQuick.Layouts
import Orbits.Backend

// Title on the left, page controls on the right; the controls wrap below the title in narrow windows.
Item {
    id: header
    property string title
    property string subtitle
    default property alias actions: tools.data
    readonly property bool narrow: width < 40 + titleColumn.implicitWidth + tools.implicitWidth
    implicitHeight: narrow && tools.implicitWidth > 0 ? titleColumn.implicitHeight + tools.implicitHeight + 12 : Math.max(titleColumn.implicitHeight, tools.implicitHeight)
    Column {
        id: titleColumn
        spacing: 3
        Txt { text: header.title; font { pixelSize: Theme.title; weight: Font.Bold; letterSpacing: -0.2 } Accessible.role: Accessible.Heading }
        Txt { text: header.subtitle; visible: text !== ""; muted: true; width: Math.min(implicitWidth, header.width); elide: Text.ElideRight }
    }
    RowLayout {
        id: tools
        spacing: 10
        y: header.narrow ? titleColumn.implicitHeight + 12 : 2
        x: header.narrow ? 0 : header.width - width
        width: Math.min(implicitWidth, header.width)
    }
}
