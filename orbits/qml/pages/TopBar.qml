import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

// The window's title bar: navigation, global search, transfers and the window buttons.
Item {
    id: bar
    required property Window window
    property bool compact: false
    property bool canGoBack: false
    property var buttons: []
    property var leftButtons: []   // shown here only while the sidebar is hidden
    signal back
    signal navigationClicked
    signal searchClicked
    implicitHeight: Theme.titleBar
    readonly property int transfers: App.badges["downloads"] ?? 0
    WindowDrag { anchors.fill: parent; window: bar.window; onToggled: bar.window.toggleMaximized(); onMenuRequested: p => menu.popup(bar, p.x, p.y) }
    PopMenu {
        id: menu
        entries: [{id: "min", label: App.tr("Minimize"), icon: "win-min"}, {id: "max", label: bar.window.maximized ? App.tr("Restore") : App.tr("Maximize"), icon: bar.window.maximized ? "win-restore" : "win-max"}, {id: "close", label: App.tr("Close"), icon: "close"}]
        onPicked: id => id === "min" ? bar.window.showMinimized() : id === "max" ? bar.window.toggleMaximized() : bar.window.close()
    }
    RowLayout {
        id: lead
        anchors { left: parent.left; leftMargin: bar.compact ? 8 : Theme.margin - 8; verticalCenter: parent.verticalCenter }
        spacing: 4
        WindowButtons { names: bar.compact ? bar.leftButtons : []; maximized: bar.window.maximized; active: bar.window.active; onMinimize: bar.window.showMinimized(); onToggleMaximized: bar.window.toggleMaximized(); onClose: bar.window.close() }
        IconButton { visible: bar.compact; symbol: "menu"; text: App.tr("Navigation"); onClicked: bar.navigationClicked() }
        IconButton { symbol: "chevron-left"; text: App.tr("Back (Alt+Left)"); enabled: bar.canGoBack; onClicked: bar.back() }
    }
    T.Button {
        id: search
        readonly property real room: tail.x - lead.x - lead.width - 24
        x: Math.max(lead.x + lead.width + 12, Math.min((bar.width - width) / 2, tail.x - width - 12))
        anchors.verticalCenter: parent.verticalCenter
        width: Math.min(420, room)
        height: 34
        visible: room > 120
        Accessible.name: App.tr("Search Everywhere (Ctrl+K)")
        onClicked: bar.searchClicked()
        Keys.onReturnPressed: click()
        contentItem: Item {
            Icon { id: glass; x: 12; anchors.verticalCenter: parent.verticalCenter; name: "search"; size: 16; color: Theme.muted }
            Txt { anchors { left: glass.right; leftMargin: 10; right: hint.left; rightMargin: 8; verticalCenter: parent.verticalCenter } text: App.tr("Search everything you have installed"); muted: true; font.pixelSize: 13 }
            Txt { id: hint; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } visible: search.width > 260; text: "Ctrl K"; color: Theme.faint; font.pixelSize: 12 }
        }
        background: Rectangle {
            radius: height / 2
            color: search.down ? Theme.pressed : search.hovered ? Theme.hover : Theme.field
            border { width: 1; color: Theme.divider }
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            FocusRing { target: search; radius: 20 }
        }
    }
    RowLayout {
        id: tail
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        spacing: 6
        IconButton { visible: !search.visible; symbol: "search"; text: App.tr("Search Everywhere (Ctrl+K)"); onClicked: bar.searchClicked() }
        T.Button {
            id: transfer
            visible: bar.transfers > 0
            implicitWidth: 34; implicitHeight: 34
            Accessible.name: App.tr("Downloads")
            onClicked: App.navigate("downloads")
            contentItem: Item { Spinner { anchors.centerIn: parent; size: 24; color: Theme.accentText } Icon { anchors.centerIn: parent; name: "download"; size: 14 } }
            background: Rectangle { radius: 17; color: transfer.hovered ? Theme.hover : "transparent"; FocusRing { target: transfer; radius: 20 } }
            Tip { text: App.tr("Downloads"); shown: transfer.hovered }
        }
        WindowButtons { names: bar.buttons; maximized: bar.window.maximized; active: bar.window.active; onMinimize: bar.window.showMinimized(); onToggleMaximized: bar.window.toggleMaximized(); onClose: bar.window.close() }
    }
}
