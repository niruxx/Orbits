import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

Rectangle {
    id: sidebar
    property bool collapsed: false
    signal menuClicked
    signal searchClicked
    signal aboutClicked
    color: Theme.sidebar
    clip: true
    Accessible.role: Accessible.Pane
    Accessible.name: App.tr("Navigation")

    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 14
            Layout.leftMargin: sidebar.collapsed ? 14 : 20
            Layout.topMargin: 16
            Layout.bottomMargin: 8
            spacing: 12
            Image { visible: !sidebar.collapsed; source: App.icon; sourceSize: Qt.size(64, 64); Layout.preferredWidth: 32; Layout.preferredHeight: 32; mipmap: true; Accessible.ignored: true }
            Txt { visible: !sidebar.collapsed; Layout.fillWidth: true; text: "Orbits"; font { pixelSize: 19; weight: Font.Bold } }
            IconButton { visible: !sidebar.collapsed; symbol: "search"; text: App.tr("Search Everywhere (Ctrl+K)"); onClicked: sidebar.searchClicked() }
            IconButton { symbol: "menu"; text: sidebar.collapsed ? App.tr("Expand Sidebar") : App.tr("Collapse Sidebar"); onClicked: sidebar.menuClicked() }
        }
        Flickable {
            id: flick
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentHeight: column.implicitHeight + 16
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            T.ScrollBar.vertical: Bar {}
            function reveal(item) {
                const y = item.mapToItem(column, 0, 0).y
                if (y < contentY) contentY = Math.max(0, y - 30)
                else if (y + item.height > contentY + height) contentY = Math.min(contentHeight - height, y + item.height - height + 16)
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
                        Rectangle { visible: group.index > 0; x: 16; width: parent.width - 32; height: 1; color: Theme.divider }
                        Txt {
                            visible: !sidebar.collapsed
                            leftPadding: 20
                            topPadding: 12
                            bottomPadding: 6
                            text: group.modelData.title.toUpperCase()
                            color: Theme.muted
                            font { pixelSize: 11; weight: Font.DemiBold; letterSpacing: 0.9 }
                            Accessible.role: Accessible.Heading
                        }
                        Item { width: 1; height: sidebar.collapsed ? 8 : 0 }
                        Repeater {
                            model: group.modelData.items
                            T.Button {
                                id: nav
                                required property var modelData
                                readonly property bool current: App.page === modelData.id
                                readonly property int badge: App.badges[modelData.id] ?? 0
                                x: 10
                                width: column.width - 20
                                height: 36
                                Accessible.role: Accessible.ListItem
                                Accessible.name: modelData.title + (badge ? ", " + badge : "")
                                Accessible.selected: current
                                onClicked: App.navigate(modelData.id)
                                onCurrentChanged: if (current) flick.reveal(nav)
                                onActiveFocusChanged: if (activeFocus) flick.reveal(nav)
                                Keys.onReturnPressed: click()
                                Keys.onDownPressed: nextItemInFocusChain(true).forceActiveFocus(Qt.TabFocusReason)
                                Keys.onUpPressed: nextItemInFocusChain(false).forceActiveFocus(Qt.BacktabFocusReason)
                                contentItem: Item {
                                    Icon { id: symbol; x: 12; anchors.verticalCenter: parent.verticalCenter; name: nav.modelData.icon; size: 19; color: nav.current ? Theme.accentText : Theme.text; opacity: nav.current || nav.hovered ? 1 : 0.82 }
                                    Txt {
                                        visible: !sidebar.collapsed
                                        anchors { left: symbol.right; leftMargin: 13; right: count.left; rightMargin: 6; verticalCenter: parent.verticalCenter }
                                        text: nav.modelData.title
                                        color: nav.current ? Theme.accentText : Theme.text
                                        font { pixelSize: 14; weight: nav.current ? Font.DemiBold : Font.Normal }
                                    }
                                    Txt { id: count; visible: !sidebar.collapsed && nav.badge > 0; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } text: nav.badge; color: nav.modelData.id === "updates" ? Theme.accentText : Theme.muted; font { pixelSize: 12; weight: nav.modelData.id === "updates" ? Font.Bold : Font.Normal } }
                                }
                                background: Rectangle {
                                    radius: Theme.radius
                                    color: nav.current ? Theme.selection : nav.hovered ? Theme.hover : "transparent"
                                    border { width: nav.current ? 1 : 0; color: Theme.mix(Theme.sidebar, Theme.accent, 0.62) }
                                    FocusRing { target: nav; inset: -1 }
                                }
                                Tip { text: nav.modelData.title; shown: sidebar.collapsed && nav.hovered }
                            }
                        }
                        Item { width: 1; height: 10 }
                    }
                }
                T.Button {
                    x: 10; width: column.width - 20; height: 36
                    id: aboutButton
                    Accessible.name: App.tr("About Orbits")
                    onClicked: sidebar.aboutClicked()
                    Keys.onReturnPressed: click()
                    contentItem: Item {
                        Icon { x: 12; anchors.verticalCenter: parent.verticalCenter; name: "info"; size: 19; opacity: 0.82 }
                        Txt { visible: !sidebar.collapsed; x: 44; anchors.verticalCenter: parent.verticalCenter; text: App.tr("About Orbits") }
                    }
                    background: Rectangle { radius: Theme.radius; color: aboutButton.hovered ? Theme.hover : "transparent"; FocusRing { target: aboutButton; inset: -1 } }
                }
            }
        }
    }
}
