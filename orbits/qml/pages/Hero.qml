import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

// The newest real entries of the daily and most used sources.
Item {
    id: hero
    property var items: []
    property int index: 0
    readonly property var item: items.length ? items[Math.min(index, items.length - 1)] : null
    readonly property var browse: item ? App.homePage.browse(item.source) : null
    visible: item !== null
    implicitHeight: visible ? Math.max(200, Math.min(300, width / 3.6)) : 0
    // Stacked in order, each fading over the one before it, so the background never shows through.
    Repeater {
        model: hero.items.length
        Thumb {
            required property int index
            readonly property bool near: Math.abs(index - hero.index) <= 1
            property bool wanted: near
            onNearChanged: if (near) wanted = true
            anchors.fill: parent
            source: wanted ? hero.items[index]?.image ?? "" : ""
            decode: 1920
            rounded: false
            opacity: index <= hero.index ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.slow; easing.type: Easing.InOutQuad } }
        }
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "#d00d0e13" }
            GradientStop { position: 0.55; color: "#500d0e13" }
            GradientStop { position: 1; color: "#000d0e13" }
        }
    }
    Corners { anchors.fill: parent; radius: Theme.radiusLarge }
    TapHandler { onTapped: hero.browse.openDetail(hero.item.key) }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    ColumnLayout {
        anchors { left: parent.left; leftMargin: 30; verticalCenter: parent.verticalCenter }
        width: Math.min(parent.width - 60, 440)
        spacing: 6
        Txt { Layout.fillWidth: true; text: hero.item?.reason ?? ""; color: "#dcd2f8"; font { pixelSize: 13; weight: Font.DemiBold } }
        Txt { Layout.fillWidth: true; text: hero.item?.title ?? ""; color: "#ffffff"; font { pixelSize: 26; weight: Font.Bold } wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
        Txt { Layout.fillWidth: true; text: hero.item?.author ?? ""; color: "#d5d6de"; maximumLineCount: 1 }
        RowLayout {
            Layout.topMargin: 10
            spacing: 8
            AppButton { kind: "primary"; symbol: hero.item?.installed ? "check" : "download"; busy: hero.item?.busy ?? false; enabled: !busy; text: hero.item?.installed ? App.tr("Set as Wallpaper") : App.tr("Install"); onClicked: hero.item.installed ? hero.browse.apply(hero.item.key) : hero.browse.install(hero.item.key) }
            AppButton { text: App.tr("Details"); onClicked: hero.browse.openDetail(hero.item.key) }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 16 }
        spacing: 6
        visible: hero.items.length > 1
        Repeater {
            model: hero.items
            T.Button {
                id: dot
                required property int index
                required property var modelData
                implicitWidth: 24; implicitHeight: 24
                Accessible.name: modelData.reason
                onClicked: hero.index = index
                background: Item { Rectangle { anchors.centerIn: parent; width: dot.index === hero.index ? 20 : 8; Behavior on width { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } height: 8; radius: 4; color: "#ffffff"; opacity: dot.index === hero.index ? 1 : 0.55 } FocusRing { target: dot; radius: 12 } }
            }
        }
    }
}
