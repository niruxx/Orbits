import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

// A discovery card on a surface: image, title, kind and its actions.
Rectangle {
    id: card
    property string image
    property string title
    property string subtitle
    property string kind
    property bool installed: false
    property bool busy: false
    property real progress: 0
    signal opened
    signal install
    signal apply
    implicitHeight: picture.height + info.implicitHeight + 24
    radius: Theme.radiusLarge
    color: Theme.surface
    border { width: 1; color: hover.hovered ? Theme.mix(Theme.surface, Theme.text, 0.25) : Theme.dark ? "transparent" : Theme.divider }
    Behavior on border.color { ColorAnimation { duration: Theme.fast } }
    Accessible.role: Accessible.ListItem
    Accessible.name: title + ", " + subtitle
    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: card.opened() }
    Item {
        id: picture
        x: 1; y: 1
        width: parent.width - 2
        height: Math.round(width / 1.75)
        Thumb { anchors.fill: parent; source: card.image; rounded: false; zoom: hover.hovered ? 1.04 : 1; fallback: card.kind === "icons" ? "icons" : card.kind === "cursors" ? "cursor" : card.kind === "theme" ? "palette" : "image" }
        Corners { anchors.fill: parent; below: false; radius: Theme.radiusLarge - 1 }
    }
    ColumnLayout {
        id: info
        anchors { left: parent.left; right: parent.right; top: picture.bottom; margins: 14; topMargin: 11 }
        spacing: 3
        Txt { Layout.fillWidth: true; text: card.title; font.weight: Font.DemiBold }
        Txt { Layout.fillWidth: true; text: card.subtitle || " "; muted: true; font.pixelSize: 13 }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 8
            spacing: 6
            Icon { name: ({"wallpaper": "image", "theme": "palette", "icons": "icons", "cursors": "cursor"})[card.kind]; size: 16; color: Theme.muted }
            Txt { Layout.fillWidth: true; muted: true; font.pixelSize: 13; text: ({"wallpaper": App.tr("Wallpaper"), "theme": App.tr("Theme"), "icons": App.tr("Icons"), "cursors": App.tr("Cursor")})[card.kind] }
            AppButton { implicitHeight: 32; leftPadding: 12; rightPadding: 12; text: App.tr("View"); Accessible.name: App.tr("View") + " " + card.title; onClicked: card.opened() }
            AppButton { implicitHeight: 32; leftPadding: 12; rightPadding: 12; kind: "primary"; busy: card.busy; enabled: !card.busy; text: card.installed ? App.tr("Apply") : App.tr("Install"); Accessible.name: text + " " + card.title; onClicked: card.installed ? card.apply() : card.install() }
        }
    }
}
