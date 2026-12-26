import QtQuick
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

Rectangle {
    id: sidebar
    property bool collapsed: false
    property real open: collapsed ? 0 : 1  // 0 shows icons only
    property real topInset: 0
    readonly property var pages: [].concat(...App.navigation.map(g => g.items.map(i => i.id)))
    signal menuClicked
    signal searchClicked
    signal aboutClicked
    color: Theme.sidebar
    topLeftRadius: Theme.windowRadius
    bottomLeftRadius: Theme.windowRadius
    clip: true
    Accessible.role: Accessible.Pane
    Accessible.name: App.tr("Navigation")
    Behavior on open { NumberAnimation { duration: Theme.slow; easing.type: Easing.OutCubic } }

    // One row: an icon that never moves and a label that fades with the sidebar.
    component Entry: T.Button {
        id: entry
        property string symbol
        property bool current: false
        property int badge: 0
        property bool important: false
        readonly property color ink: current ? Theme.accentInk : Theme.text
        x: 10
        width: parent ? parent.width - 20 : 0
        height: 36
        Accessible.name: text + (badge ? ", " + badge : "")
        Keys.onReturnPressed: click()
        contentItem: Item {
            Icon { id: glyph; x: 12; anchors.verticalCenter: parent.verticalCenter; name: entry.symbol; size: 19; color: entry.ink; opacity: entry.current || entry.hovered ? 1 : 0.75; Behavior on opacity { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } } }
            Txt {
                visible: opacity > 0
                opacity: sidebar.open
                x: 44
                width: Theme.sidebarWidth - 20 - x - (entry.badge ? count.width + 16 : 10)
                anchors.verticalCenter: parent.verticalCenter
                text: entry.text
                color: entry.ink
                font { pixelSize: 14; weight: entry.current ? Font.DemiBold : Font.Normal }
                Behavior on color { ColorAnimation { duration: Theme.fast } }
            }
            Rectangle {
                id: count
                visible: entry.badge > 0 && opacity > 0
                opacity: sidebar.open
                x: Theme.sidebarWidth - 20 - width - 8
                anchors.verticalCenter: parent.verticalCenter
                width: Math.max(height, number.implicitWidth + 12)
                height: 20
                radius: 10
                color: entry.current ? Theme.mix(Theme.accent, Theme.accentInk, 0.2) : entry.important ? Theme.accent : Theme.mix(Theme.sidebar, Theme.text, 0.09)
                Txt { id: number; anchors.centerIn: parent; text: entry.badge; color: entry.current || entry.important ? Theme.accentInk : Theme.muted; font { pixelSize: 11; weight: Font.DemiBold } }
            }
        }
        background: Rectangle {
            radius: Theme.radius
            color: entry.hovered && !entry.current ? Theme.hover : Theme.clear(Theme.hover)
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            FocusRing { target: entry; inset: -1 }
        }
        Tip { text: entry.text; shown: sidebar.collapsed && entry.hovered }
    }

    OrbitArt {
        width: parent.width
        height: head.height + 14
        opacity: sidebar.open
        visible: opacity > 0
        center: Qt.point(logo.x + logo.width / 2, logo.y + logo.height / 2)
        progress: Math.max(0, sidebar.pages.indexOf(App.page)) / Math.max(1, sidebar.pages.length - 1)
    }
    Item {
        id: head
        width: parent.width
        height: sidebar.topInset + 72
        WindowDrag { anchors.fill: parent }
        Image { id: logo; x: 18; y: sidebar.topInset + 18; width: 32; height: 32; opacity: sidebar.open; visible: opacity > 0; source: App.icon; sourceSize: Qt.size(64, 64); mipmap: true; Accessible.ignored: true }
        Txt { x: 62; anchors.verticalCenter: logo.verticalCenter; opacity: sidebar.open; visible: opacity > 0; text: "Orbits"; font { pixelSize: 19; weight: Font.Bold; letterSpacing: -0.2 } }
        IconButton { x: menu.x - width - 4; anchors.verticalCenter: logo.verticalCenter; opacity: sidebar.open; visible: opacity > 0.5; symbol: "search"; text: App.tr("Search Everywhere (Ctrl+K)"); onClicked: sidebar.searchClicked() }
        IconButton { id: menu; x: parent.width - width - 14; anchors.verticalCenter: logo.verticalCenter; symbol: "menu"; text: sidebar.collapsed ? App.tr("Expand Sidebar") : App.tr("Collapse Sidebar"); onClicked: sidebar.menuClicked() }
    }
    Flickable {
        id: flick
        anchors { fill: parent; topMargin: head.height }
        contentHeight: column.implicitHeight + 16
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        T.ScrollBar.vertical: Bar {}
        SmoothWheel { view: flick }
        NumberAnimation { id: follow; target: flick; property: "contentY"; duration: Theme.slow; easing.type: Easing.OutCubic }
        function reveal(item) {
            const y = item.mapToItem(column, 0, 0).y
            const goal = y - 34 < contentY ? Math.max(0, y - 34) : y + item.height + 52 > contentY + height ? Math.min(contentHeight - height, y + item.height + 52 - height) : contentY
            if (goal === contentY || height <= 0) return
            follow.stop()
            follow.to = goal
            follow.start()
        }
        // The highlight glides from the previous page's row to the new one.
        Rectangle {
            id: marker
            property Item row: null
            property real start: 0
            property real travel: 1
            readonly property real goal: row ? row.parent.y + row.y : 0
            function moveTo(item) {
                const first = !row, from = y
                glide.stop()
                travel = first ? 1 : 0
                start = from
                row = item
                if (!first) glide.start()
            }
            visible: !!row
            x: 10
            y: start + (goal - start) * travel
            width: column.width - 20
            height: 36
            radius: Theme.radius
            color: Theme.accent
            NumberAnimation { id: glide; target: marker; property: "travel"; from: 0; to: 1; duration: Theme.slow; easing.type: Easing.OutQuint }
        }
        Column {
            id: column
            width: flick.width
            Repeater {
                model: App.navigation
                Column {
                    id: group
                    required property var modelData
                    required property int index
                    width: column.width
                    Item {
                        width: parent.width
                        height: group.index ? 10 + 24 * sidebar.open : 0
                        visible: height > 0
                        Rectangle { anchors.centerIn: parent; width: 20; height: 1; color: Theme.border; opacity: 1 - sidebar.open }
                        Txt {
                            x: 22
                            anchors { bottom: parent.bottom; bottomMargin: 6 }
                            opacity: sidebar.open
                            text: group.modelData.title
                            color: Theme.muted
                            font { pixelSize: 12; weight: Font.DemiBold }
                            Accessible.role: Accessible.Heading
                        }
                    }
                    Repeater {
                        model: group.modelData.items
                        Entry {
                            id: nav
                            required property var modelData
                            text: modelData.title
                            symbol: modelData.icon
                            current: App.page === modelData.id
                            badge: App.badges[modelData.id] ?? 0
                            important: modelData.id === "updates"
                            Accessible.role: Accessible.ListItem
                            Accessible.selected: current
                            onClicked: App.navigate(modelData.id)
                            onCurrentChanged: if (current) { marker.moveTo(nav); flick.reveal(nav) }
                            Component.onCompleted: if (current) marker.moveTo(nav)
                            onActiveFocusChanged: if (activeFocus) flick.reveal(nav)
                            Keys.onDownPressed: nextItemInFocusChain(true).forceActiveFocus(Qt.TabFocusReason)
                            Keys.onUpPressed: nextItemInFocusChain(false).forceActiveFocus(Qt.BacktabFocusReason)
                        }
                    }
                }
            }
            Entry { symbol: "info"; text: App.tr("About Orbits"); onClicked: sidebar.aboutClicked() }
        }
    }
    // Rows fade out under the logo instead of being cut off.
    Rectangle {
        y: head.height
        width: parent.width - 12
        height: 16
        opacity: Math.min(1, flick.contentY / 16)
        visible: opacity > 0
        gradient: Gradient { GradientStop { position: 0; color: Theme.sidebar } GradientStop { position: 1; color: Theme.clear(Theme.sidebar) } }
    }
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.divider }
}
