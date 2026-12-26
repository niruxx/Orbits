import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import QtQuick.Window
import Orbits.Backend
import Orbits.UI
import "pages"

Window {
    id: window
    title: "Orbits"
    width: App.windowSize.width
    height: App.windowSize.height
    minimumWidth: 380
    minimumHeight: 500
    color: Theme.background
    visible: false

    property var visited: ({})
    readonly property bool compact: width < 760
    property bool collapsed: App.sidebarCollapsed
    function visit(page) { if (!visited[page]) visited = Object.assign({[page]: true}, visited) }
    function currentPage() { for (let i = 0; i < stack.children.length; i++) { const l = stack.children[i]; if (l.item && l.visible) return l.item } return null }

    Component.onCompleted: { Pick.window = window; visit(App.page) }
    onClosing: if (visibility === Window.Windowed) App.saveWindowSize(width, height)
    Connections {
        target: App
        function onPageChanged() { window.visit(App.page); drawer.close() }
        function onRaiseRequested() { window.raise(); window.requestActivate() }
        function onWelcomeRequested() { welcome.active = true }
        function onSearchRequested(text) { searchSheet.show(text) }
        function onSwitcherRequested() { switcher.open() }
        function onQuestionAsked(id, title, text, buttons, cancel) { questions.ask(id, title, text, buttons, cancel) }
        function onRejectionReported(title, text) { rejection.title = title; rejectionText.text = text; rejection.open() }
        function onToastRequested(id, text, seconds, button) { toasts.show(id, text, seconds, button) }
    }

    Shortcut { sequences: ["Ctrl+Q"]; context: Qt.ApplicationShortcut; onActivated: Qt.quit() }
    Shortcut { sequences: ["Ctrl+K"]; context: Qt.ApplicationShortcut; onActivated: searchSheet.show("") }
    Shortcut { sequences: ["Ctrl+Shift+K"]; context: Qt.ApplicationShortcut; onActivated: switcher.open() }
    Shortcut { sequences: ["Ctrl+,"]; onActivated: App.navigate("settings") }
    Shortcut { sequences: ["Ctrl+F"]; onActivated: { const p = window.currentPage(); if (p && p.focusSearch) p.focusSearch(); else searchSheet.show("") } }
    Shortcut { sequences: ["F5", "Ctrl+R"]; onActivated: { const p = window.currentPage(); if (p && p.refresh) p.refresh() } }
    Shortcut { sequences: ["F9"]; onActivated: window.toggleSidebar() }
    function toggleSidebar() { if (compact) { drawer.opened ? drawer.close() : drawer.open() } else { collapsed = !collapsed; App.saveSidebar(collapsed) } }

    RowLayout {
        anchors.fill: parent
        spacing: 0
        enabled: !welcome.active
        Sidebar {
            visible: !window.compact
            collapsed: window.collapsed
            Layout.fillHeight: true
            Layout.preferredWidth: collapsed ? 64 : Theme.sidebarWidth
            onMenuClicked: window.toggleSidebar()
            onSearchClicked: searchSheet.show("")
            onAboutClicked: about.open()
            Behavior on Layout.preferredWidth { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            RowLayout {
                visible: window.compact
                Layout.leftMargin: 12
                Layout.topMargin: 8
                IconButton { symbol: "menu"; text: App.tr("Navigation"); onClicked: drawer.open() }
                Txt { text: "Orbits"; font.weight: Font.DemiBold }
            }
            Item {
                id: stack
                Layout.fillWidth: true
                Layout.fillHeight: true
                // Visited pages stay loaded, so scroll positions, filters and results survive navigation.
                Repeater {
                    model: [].concat(...App.navigation.map(g => g.items.map(i => i.id)))
                    Loader {
                        required property string modelData
                        readonly property bool showing: App.page === modelData
                        anchors.fill: parent
                        active: !!window.visited[modelData]
                        visible: showing
                        focus: showing
                        onLoaded: if (showing) item.shown()
                        onShowingChanged: if (showing && item) item.shown()
                        Component.onCompleted: setSource("pages/" + App.pageComponent(modelData) + ".qml", {pageId: modelData})
                    }
                }
            }
        }
    }

    C.Drawer {
        id: drawer
        width: Math.min(Theme.sidebarWidth, window.width * 0.85)
        height: window.height
        interactive: window.compact
        background: Rectangle { color: Theme.sidebar }
        C.Overlay.modal: Rectangle { color: Theme.scrim }
        Loader {
            anchors.fill: parent
            active: window.compact
            sourceComponent: Sidebar { onMenuClicked: drawer.close(); onSearchClicked: { drawer.close(); searchSheet.show("") } onAboutClicked: { drawer.close(); about.open() } }
        }
    }

    Loader { id: welcome; anchors.fill: parent; z: 5; active: App.firstRun; sourceComponent: Welcome { onDone: page => { App.finishWelcome(page); welcome.active = false } } }
    ItemDetail { id: detail }
    LibraryDetail { id: libraryDetail }
    SearchSheet { id: searchSheet }
    SwitcherSheet { id: switcher }
    AboutSheet { id: about }
    ApplyLookSheet { id: applyLook }
    Questions { id: questions }
    Sheet {
        id: rejection
        preferredWidth: 520
        onClosed: App.rejectionsRead()
        Txt { id: rejectionText; Layout.fillWidth: true; wrapMode: Text.Wrap; lineHeight: 1.25 }
        footer: [Item { Layout.fillWidth: true }, AppButton { text: App.tr("Close"); onClicked: rejection.close() }]
    }
    Toasts { id: toasts; anchors { bottom: parent.bottom; bottomMargin: 76; horizontalCenter: parent.horizontalCenter } z: 100 }
}
