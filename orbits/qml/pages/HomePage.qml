import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var home: App.homePage
    readonly property var ids: home.visible
    function shown() { home.shown() }
    function refresh() { home.refresh() }
    function focusSearch() { searchItem.forceActiveFocus() }

    ListView {
        id: list
        anchors.fill: parent
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        cacheBuffer: 1600
        spacing: 30
        bottomMargin: 32
        model: page.ids
        T.ScrollBar.vertical: Bar { topPadding: 72 }
        SmoothWheel { view: list }
        header: ColumnLayout {
            z: 3
            width: list.width - Theme.margin * 2
            x: Theme.margin
            spacing: 18
            PageHeader {
                pin: list
                squeeze: 140
                Layout.fillWidth: true
                Layout.topMargin: Theme.pageTop
                title: App.tr("Home")
                subtitle: App.tr("Discover wallpapers, themes, icons and more")
                SearchField { id: search; placeholderText: App.tr("Search every store…"); Layout.fillWidth: true; Layout.preferredWidth: 300; delay: 500; text: page.home.query; onSearched: t => page.home.setQuery(t); Component.onCompleted: page.searchItem = search }
                DropDown { name: App.tr("Source"); options: page.home.sources; value: page.home.source; onPicked: v => page.home.setSource(v) }
                IconButton { outlined: true; symbol: "refresh"; text: App.tr("Refresh"); onClicked: page.home.refresh() }
            }
            ChipRow { Layout.fillWidth: true; name: App.tr("Category"); options: page.home.filters; value: page.home.filter; onPicked: v => page.home.setFilter(v) }
            Hero { Layout.fillWidth: true; items: page.home.filter === "all" || page.home.filter === "wallpaper" ? page.home.featured : [] }
            Item { implicitHeight: 6; visible: page.ids.length > 0 }
        }
        delegate: Item {
            required property string modelData
            width: list.width
            height: body.implicitHeight
            HomeSection { id: body; x: Theme.margin; width: parent.width - Theme.margin * 2; sectionId: modelData; single: page.ids.length === 1 }
        }
        // Stay at the top while the featured image appears above the first section.
        property bool scrolled: false
        onMovementStarted: scrolled = true
        onHeaderItemChanged: scrolled = false
        Connections { target: list.headerItem; function onHeightChanged() { if (!list.scrolled) list.positionViewAtBeginning() } }
        EmptyState { anchors.centerIn: parent; width: parent.width; visible: page.ids.length === 0; icon: "search"; title: App.tr("Nothing to Search Here"); text: App.tr("The selected source doesn't support search.") }
    }
    property SearchField searchItem
}
