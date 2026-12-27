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
    // The interface draws its own title bar and rounded corners.
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    visible: false
    readonly property bool maximized: visibility === Window.Maximized || visibility === Window.FullScreen
    function toggleMaximized() { maximized ? showNormal() : showMaximized() }
    function showWindowMenu(item, x, y) { windowMenu.popup(item, x, y) }
    Binding { target: Theme; property: "windowRadius"; value: window.maximized || App.squareWindow ? 0 : Theme.radiusLarge }
    Binding { target: Theme; property: "controlsWidth"; value: controls.width + 28 }
    Binding { target: Theme; property: "controlsInset"; value: window.compact ? 0 : controls.width + 28 }
    // Buttons on the left sit above the sidebar's logo. The collapsed sidebar is too narrow, so they move to the right.
    readonly property var leftButtons: (collapsed && !compact) || welcome.active ? [] : App.windowButtons.left
    readonly property var rightButtons: leftButtons.length ? App.windowButtons.right : App.windowButtons.left.concat(App.windowButtons.right)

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

    Rectangle { anchors.fill: parent; color: Theme.background; radius: Theme.windowRadius }
    Item {
        id: body
        anchors.fill: parent
        enabled: !welcome.active
        clip: true
        Sidebar {
            id: sidebar
            visible: !window.compact
            collapsed: window.collapsed
            topInset: window.leftButtons.length ? 36 : 0
            width: Theme.sidebarRail + (Theme.sidebarWidth - Theme.sidebarRail) * open
            height: parent.height
            onMenuClicked: window.toggleSidebar()
            onSearchClicked: searchSheet.show("")
            onAboutClicked: about.open()
        }
        Item {
            id: narrowBar
            visible: window.compact
            width: parent.width
            height: Theme.titleBar
            WindowDrag { anchors.fill: parent }
            Row {
                x: 8 + (window.leftButtons.length ? leftControls.width + 8 : 0)
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6
                IconButton { symbol: "menu"; text: App.tr("Navigation"); onClicked: drawer.open() }
                Txt { anchors.verticalCenter: parent.verticalCenter; text: "Orbits"; font.weight: Font.DemiBold }
            }
        }
        Item {
            id: stack
            // The page takes its final width at once and then slides, so its cards are arranged once instead of on every frame.
            x: window.compact ? 0 : sidebar.width
            y: window.compact ? narrowBar.height : 0
            width: parent.width - (window.compact ? 0 : window.collapsed ? Theme.sidebarRail : Theme.sidebarWidth)
            height: parent.height - y
            // Visited pages stay loaded, so scroll positions, filters and results survive navigation.
            Repeater {
                model: [].concat(...App.navigation.map(g => g.items.map(i => i.id)))
                Loader {
                    id: page
                    required property string modelData
                    readonly property bool showing: App.page === modelData
                    width: parent.width
                    height: parent.height
                    active: !!window.visited[modelData]
                    visible: showing
                    focus: showing
                    transform: Translate { id: rise }
                    onLoaded: if (showing) item.shown()
                    onShowingChanged: {
                        enter.stop()
                        if (!showing) return
                        if (item) item.shown()
                        if (Theme.normal === 0) { opacity = 1; rise.y = 0; return }
                        opacity = 0
                        rise.y = 10
                        Qt.callLater(enter.restart)  // after a first visit has finished loading, so no frames are lost
                    }
                    ParallelAnimation {
                        id: enter
                        NumberAnimation { target: page; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
                        NumberAnimation { target: rise; property: "y"; to: 0; duration: Theme.slow; easing.type: Easing.OutQuint }
                    }
                    Component.onCompleted: setSource("pages/" + App.pageComponent(modelData) + ".qml", {pageId: modelData})
                }
            }
        }
    }

    WindowButtons {
        id: controls
        z: 10
        x: parent.width - width - 12
        y: window.compact ? (Theme.titleBar - height) / 2 : Theme.pageTop + 2 + (Theme.control - height) / 2
        names: window.rightButtons
        maximized: window.maximized
        active: window.active
        onMinimize: window.showMinimized()
        onToggleMaximized: window.toggleMaximized()
        onClose: window.close()
    }
    WindowButtons {
        id: leftControls
        z: 10
        x: 12
        y: window.compact ? controls.y : 10
        names: window.leftButtons
        maximized: window.maximized
        active: window.active
        onMinimize: window.showMinimized()
        onToggleMaximized: window.toggleMaximized()
        onClose: window.close()
    }
    PopMenu {
        id: windowMenu
        entries: [{id: "min", label: App.tr("Minimize"), icon: "win-min"}, {id: "max", label: window.maximized ? App.tr("Restore") : App.tr("Maximize"), icon: window.maximized ? "win-restore" : "win-max"}, {id: "close", label: App.tr("Close"), icon: "close"}]
        onPicked: id => id === "min" ? window.showMinimized() : id === "max" ? window.toggleMaximized() : window.close()
    }
    Rectangle { anchors.fill: parent; z: 50; visible: !window.maximized; color: "transparent"; radius: Theme.windowRadius; border { width: 1; color: Theme.border } }
    WindowEdges { z: 60; window: window; visible: !window.maximized }

    C.Drawer {
        id: drawer
        width: Math.min(Theme.sidebarWidth, window.width * 0.85)
        height: window.height
        interactive: window.compact
        background: Rectangle { color: Theme.sidebar; topLeftRadius: Theme.windowRadius; bottomLeftRadius: Theme.windowRadius }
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
