import QtQuick
import QtQuick.Layouts

// Image on top, title and author underneath. The action appears on hover or keyboard focus.
Item {
    id: card
    property string image
    property string title
    property string subtitle
    property string action
    property string actionSymbol: "download"
    property string badge
    property bool busy: false
    property real progress: 0
    property bool current: false
    property string fallback: "image"
    property real ratio: 1.5
    property alias overlay: overlayBox.data
    readonly property real imageHeight: width / ratio
    readonly property bool hot: hover.hovered || current
    signal activated
    signal triggered
    signal contextRequested(point position)
    implicitHeight: imageHeight + 52
    Accessible.role: Accessible.ListItem
    Accessible.name: title + (subtitle ? ", " + subtitle : "") + (badge ? ", " + badge : "")
    Accessible.onPressAction: activated()

    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: card.activated() }
    TapHandler { acceptedButtons: Qt.RightButton; onTapped: point => card.contextRequested(point.position) }
    TapHandler { acceptedDevices: PointerDevice.TouchScreen; onLongPressed: card.contextRequested(point.position) }

    Item {
        width: parent.width
        height: card.imageHeight
        Thumb { anchors.fill: parent; source: card.image; fallback: card.fallback; decode: 640; zoom: hover.hovered ? 1.04 : 1 }
        Item { id: overlayBox; anchors.fill: parent }
        Rectangle { anchors.fill: parent; radius: Theme.radiusLarge; color: "transparent"; opacity: card.current || card.hot ? 1 : 0; border { width: card.current ? 2 : 1; color: card.current ? Theme.accent : Theme.mix(Theme.background, Theme.text, 0.35) } Behavior on opacity { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } } }
        Rectangle {
            visible: card.badge !== "" && !card.busy
            anchors { left: parent.left; bottom: parent.bottom; margins: 8 }
            width: badgeRow.implicitWidth + 14
            height: 22
            radius: 11
            color: Theme.mix("#101116", "#101116", 0)
            opacity: 0.86
            Row { id: badgeRow; anchors.centerIn: parent; spacing: 4
                Icon { name: "check"; size: 12; color: "#eeeff4"; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: card.badge; color: "#eeeff4"; font { pixelSize: 11; weight: Font.Medium } anchors.verticalCenter: parent.verticalCenter }
            }
        }
        AppButton {
            anchors { right: parent.right; bottom: parent.bottom; margins: 8 }
            implicitHeight: 32
            visible: card.action !== "" && !card.busy && opacity > 0
            opacity: card.hot ? 1 : 0
            focusPolicy: Qt.NoFocus
            kind: "primary"
            symbol: card.actionSymbol
            text: card.action
            onClicked: card.triggered()
            Behavior on opacity { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
        }
        Rectangle {
            visible: card.busy
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 8 }
            height: 14
            radius: 7
            color: "#cc101116"
            ProgressLine { anchors { fill: parent; margins: 5 } value: card.progress }
        }
    }
    Column {
        y: card.imageHeight + 8
        width: parent.width
        spacing: 2
        Txt { width: parent.width; text: card.title; font.weight: Font.DemiBold }
        Txt { width: parent.width; text: card.subtitle; muted: true; font.pixelSize: 13 }
    }
}
