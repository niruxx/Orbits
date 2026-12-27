import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

// Search, filters and results of one store. Used by wallpapers, themes and boot themes.
FocusScope {
    id: view
    property var browse
    property string title
    property string subtitle
    property bool compactHeader: false
    property bool asList: false
    property bool isVisible: visible
    function focusSearch() { if (browse.supportsSearch) search.forceActiveFocus() }

    ColumnLayout {
        anchors.fill: parent
        spacing: 14
        PageHeader {
            id: header
            squeeze: 180
            Layout.fillWidth: true
            title: view.title
            subtitle: view.subtitle
            visible: true
            SearchField {
                id: search
                visible: view.browse.supportsSearch
                Layout.fillWidth: true
                Layout.preferredWidth: 340
                placeholderText: App.tr("Search {name}…").replace("{name}", view.browse.title)
                onSearched: t => view.browse.setQuery(t)
            }
            DropDown { visible: view.browse.sorts.length > 1; name: App.tr("Sort by"); options: view.browse.sorts; value: view.browse.sort; onPicked: v => view.browse.setSort(v) }
            IconButton { outlined: true; symbol: "refresh"; text: App.tr("Refresh (F5)"); onClicked: view.browse.reload() }
            IconButton { outlined: true; symbol: view.asList ? "grid" : "list"; text: view.asList ? App.tr("Grid View") : App.tr("List View"); onClicked: view.asList = !view.asList }
        }
        Banner { Layout.fillWidth: true; visible: view.browse.offline; icon: "wifi-off"; text: App.offline ? App.tr("Offline mode is on — showing cached results") : App.tr("You are offline — showing a cached catalogue") }
        Flow {
            Layout.fillWidth: true
            spacing: 24
            CheckItem { text: App.tr("Hide Installed"); checked: view.browse.hideInstalled; onToggled: view.browse.setHideInstalled(checked) }
            CheckItem { visible: view.browse.itemKind === "wallpaper"; text: App.tr("Fits My Screen"); checked: view.browse.fitsScreen; onToggled: view.browse.setFitsScreen(checked) }
        }
        ChipRow { Layout.fillWidth: true; visible: options.length > 0; name: App.tr("Category"); options: view.browse.categories; value: view.browse.category; onPicked: v => view.browse.setCategory(v) }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            CardGrid {
                id: grid
                name: view.title || App.tr("Discover")
                anchors { fill: parent; rightMargin: -gutter }
                focus: !view.asList
                visible: !view.asList && view.browse.rows.count > 0
                model: view.asList ? null : view.browse.rows
                onOpened: index => view.browse.openDetail(view.browse.rows.get(index).key)
                onActed: index => view.act(view.browse.rows.get(index))
                onNearEnd: view.browse.loadMore()
                footer: Item { width: grid.width; height: 56; Spinner { anchors.centerIn: parent; visible: view.browse.loadingMore; size: 26 } }
                delegate: ItemCard {
                    id: card
                    required property int index
                    required property string key
                    required property string author
                    required property bool installed
                    required title
                    required image
                    required busy
                    required progress
                    width: grid.cardWidth
                    subtitle: author
                    badge: installed ? App.tr("Installed") : ""
                    action: installed ? (view.browse.itemKind === "wallpaper" ? App.tr("Apply") : App.tr("Use")) : App.tr("Install")
                    actionSymbol: installed ? "check" : "download"
                    current: GridView.isCurrentItem && grid.activeFocus
                    onActivated: { grid.currentIndex = index; view.browse.openDetail(key) }
                    onTriggered: view.act(card)
                    onContextRequested: position => { menu.item = {key: key, installed: installed}; menu.popup(card, position.x, position.y) }
                }
            }
            ListView {
                id: list
                anchors.fill: parent
                visible: view.asList && view.browse.rows.count > 0
                model: view.asList ? view.browse.rows : null
                clip: true
                spacing: 2
                reuseItems: true
                activeFocusOnTab: true
                boundsBehavior: Flickable.StopAtBounds
                onAtYEndChanged: if (atYEnd) view.browse.loadMore()
                Keys.onReturnPressed: if (currentIndex >= 0) view.browse.openDetail(view.browse.rows.get(currentIndex).key)
                T.ScrollBar.vertical: Bar {}
                SmoothWheel { view: list }
                delegate: T.ItemDelegate {
                    id: line
                    required property int index
                    required property string key
                    required property string title
                    required property string author
                    required property string image
                    required property string resolution
                    required property bool installed
                    required property bool busy
                    width: list.width - 12
                    height: 68
                    Accessible.name: title + ", " + author
                    onClicked: view.browse.openDetail(key)
                    background: Rectangle { radius: Theme.radius; color: line.hovered ? Theme.hover : Theme.clear(Theme.hover); FocusRing { visible: line.ListView.isCurrentItem && list.activeFocus; inset: 0 } }
                    contentItem: RowLayout {
                        spacing: 14
                        Thumb { Layout.leftMargin: 8; implicitWidth: 84; implicitHeight: 54; radius: 6; decode: 320; source: line.image; behind: line.hovered ? Theme.hover : Theme.background }
                        ColumnLayout { Layout.fillWidth: true; spacing: 2; Txt { Layout.fillWidth: true; text: line.title; font.weight: Font.DemiBold } Txt { Layout.fillWidth: true; text: [line.author, line.resolution].filter(Boolean).join(" · "); muted: true; font.pixelSize: 13 } }
                        AppButton { Layout.rightMargin: 8; implicitHeight: 32; kind: line.installed ? "normal" : "primary"; busy: line.busy; enabled: !line.busy; symbol: line.installed ? "" : "download"; text: line.installed ? (view.browse.itemKind === "wallpaper" ? App.tr("Apply") : App.tr("Use")) : App.tr("Install"); onClicked: view.act(line) }
                    }
                }
            }
            EmptyState {
                anchors.fill: parent
                visible: view.browse.rows.count === 0 && view.browse.state !== "idle"
                readonly property bool filtered: view.browse.state === "ready"
                busy: view.browse.state === "loading" || (filtered && view.browse.loadingMore)
                icon: view.browse.state === "error" ? "wifi-off" : "search"
                title: busy ? App.tr("Loading…") : view.browse.state === "error" ? App.tr("Couldn't Load") : App.tr("Nothing Found")
                text: busy ? "" : view.browse.state === "error" ? view.browse.error : filtered ? App.tr("Everything loaded so far is hidden by your filters.") : App.tr("Try another search or category.")
                action: view.browse.state === "error" ? App.tr("Try Again") : filtered && view.browse.hasMore && !busy ? App.tr("Load More") : ""
                onTriggered: view.browse.state === "error" ? view.browse.reload() : view.browse.loadMore()
            }
        }
    }
    function act(row) { row.installed ? view.browse.apply(row.key) : view.browse.install(row.key) }
    PopMenu {
        id: menu
        property var item: ({})
        entries: [{id: "open", label: App.tr("Details"), icon: "info"}].concat(item.installed
            ? [{id: "apply", label: view.browse.applyLabel, icon: "check"}, {id: "uninstall", label: App.tr("Uninstall"), icon: "trash", danger: true}]
            : [{id: "install", label: App.tr("Install"), icon: "download"}, {id: "both", label: App.tr("Install and Apply"), icon: "check"}])
        onPicked: id => { const b = view.browse, k = item.key; if (id === "open") b.openDetail(k); else if (id === "apply") b.apply(k); else if (id === "uninstall") b.uninstall(k); else if (id === "install") b.install(k); else b.installAndApply(k) }
    }
}
