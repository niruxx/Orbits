import QtQuick
import QtQuick.Layouts
import Orbits.Backend

// Title on the left, page controls on the right; the controls wrap below the title in narrow windows.
// This row is also the window's title bar: its empty space moves the window, and it leaves room for the window buttons.
Item {
    id: header
    property string title
    property string subtitle
    property real squeeze: 0         // how much narrower a stretching control may get before the controls wrap
    property Flickable pin: null     // the scrolling view this header stays on top of
    default property alias actions: tools.data
    readonly property real leftGap: pin && parent ? parent.x + x : Theme.margin
    readonly property real rightGap: pin && parent ? pin.width - parent.x - x - width : Theme.margin
    readonly property real room: width - Math.max(0, Theme.controlsInset - rightGap)
    readonly property bool narrow: room < 40 + titleColumn.implicitWidth + tools.implicitWidth - squeeze
    readonly property real shift: pin && parent ? Math.max(0, pin.contentY - parent.y) : 0
    implicitHeight: narrow && tools.implicitWidth > 0 ? titleColumn.implicitHeight + tools.implicitHeight + 12 : Math.max(titleColumn.implicitHeight, tools.implicitHeight)
    z: pin ? 10 : 0
    transform: Translate { y: header.shift }
    Rectangle {
        x: -header.leftGap
        y: -Theme.pageTop
        width: header.width + header.leftGap + header.rightGap
        height: header.height + Theme.pageTop + 12
        color: header.pin ? Theme.background : Theme.clear(Theme.background)
        topRightRadius: Theme.windowRadius
        WindowDrag { anchors.fill: parent }
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.divider; opacity: header.shift > 4 ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
    }
    Column {
        id: titleColumn
        spacing: 3
        Txt { text: header.title; width: Math.min(implicitWidth, header.room); font { pixelSize: Theme.title; weight: Font.Bold; letterSpacing: -0.2 } Accessible.role: Accessible.Heading }
        Txt { text: header.subtitle; visible: text !== ""; muted: true; width: Math.min(implicitWidth, header.room); elide: Text.ElideRight }
    }
    RowLayout {
        id: tools
        spacing: 10
        y: header.narrow ? titleColumn.implicitHeight + 12 : 2
        x: header.narrow ? 0 : header.room - width
        width: Math.min(implicitWidth, header.narrow ? header.width : header.room - titleColumn.implicitWidth - 40)
    }
}
