import QtQuick
import QtQuick.Layouts

// A titled group of rows separated by hairlines.
ColumnLayout {
    id: section
    property string title
    property string subtitle
    default property alias rows: body.data
    property alias titleActions: tools.data
    spacing: 8
    RowLayout {
        Layout.fillWidth: true
        visible: section.title !== "" || section.subtitle !== ""
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            Txt { Layout.fillWidth: true; visible: text !== ""; text: section.title; font { pixelSize: Theme.heading; weight: Font.DemiBold } Accessible.role: Accessible.Heading }
            Txt { Layout.fillWidth: true; visible: text !== ""; text: section.subtitle; muted: true; font.pixelSize: 13; wrapMode: Text.Wrap }
        }
        RowLayout { id: tools; spacing: 8 }
    }
    Rectangle {
        Layout.fillWidth: true
        // Collapses instead of hiding: a hidden parent would hide the rows that decide whether it is empty.
        implicitHeight: body.implicitHeight > 0 ? body.implicitHeight + 8 : 0
        Layout.topMargin: body.implicitHeight > 0 ? 0 : -section.spacing
        radius: Theme.radiusLarge
        color: Theme.surface
        border { width: Theme.dark || height < 1 ? 0 : 1; color: Theme.divider }
        ColumnLayout { id: body; anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 4 } spacing: 0 }
    }
}
