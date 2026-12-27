import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend

// A modal dialog with a title, scrolling content and an optional footer.
T.Popup {
    id: sheet
    property string title
    property string subtitle
    property int preferredWidth: 640
    property alias footer: footerRow.data
    property alias headerActions: headerRow.data
    default property alias content: column.data
    spacing: 14
    property bool scrolls: true
    parent: T.Overlay.overlay
    anchors.centerIn: parent
    modal: true
    focus: true
    dim: true
    width: parent ? Math.min(preferredWidth, parent.width - 32) : preferredWidth
    height: parent ? Math.min(implicitHeight, parent.height - 48) : implicitHeight
    implicitHeight: header.implicitHeight + column.implicitHeight + (footerRow.children.length ? footerBox.implicitHeight : 0) + 50
    padding: 0
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutside
    enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic } NumberAnimation { property: "scale"; from: 0.95; to: 1; duration: Theme.slow; easing.type: Easing.OutCubic } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.fast; easing.type: Easing.OutCubic } NumberAnimation { property: "scale"; to: 0.97; duration: Theme.fast; easing.type: Easing.InCubic } }
    T.Overlay.modal: Rectangle { color: Theme.scrim; radius: Theme.windowRadius; Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
    background: Rectangle { color: Theme.background; radius: Theme.radiusLarge; border { width: 1; color: Theme.border } }
    // The item Qt creates for a popup already has the dialog role, but no name.
    Component.onCompleted: contentItem.parent.Accessible.name = Qt.binding(() => sheet.title)
    contentItem: ColumnLayout {
        spacing: 0
        RowLayout {
            id: header
            Layout.fillWidth: true
            Layout.margins: 16
            Layout.leftMargin: 24
            Layout.bottomMargin: 10
            spacing: 8
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Txt { Layout.fillWidth: true; text: sheet.title; font { pixelSize: 19; weight: Font.Bold } Accessible.role: Accessible.Heading }
                Txt { Layout.fillWidth: true; visible: text !== ""; text: sheet.subtitle; muted: true; wrapMode: Text.Wrap }
            }
            RowLayout { id: headerRow; spacing: 6 }
            IconButton { symbol: "close"; text: App.tr("Close"); onClicked: sheet.close() }
        }
        Flickable {
            id: flick
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentHeight: column.implicitHeight + 20
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            interactive: contentHeight > height
            T.ScrollBar.vertical: Bar {}
            SmoothWheel { view: flick }
            ColumnLayout { id: column; x: 24; y: 4; width: flick.width - 48; spacing: sheet.spacing }
        }
        Rectangle {
            id: footerBox
            Layout.fillWidth: true
            visible: footerRow.children.length > 0
            implicitHeight: footerRow.implicitHeight + 28
            color: "transparent"
            Rectangle { width: parent.width; height: 1; color: Theme.divider }
            RowLayout { id: footerRow; anchors { fill: parent; margins: 14; leftMargin: 24; rightMargin: 24 } spacing: 8 }
        }
    }
}
