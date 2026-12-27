import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var library: App.libraryPage
    function shown() { library.shown() }
    function refresh() { library.shown() }
    function focusSearch() { search.forceActiveFocus() }
    DropArea { anchors.fill: parent; onDropped: drop => { if (drop.hasUrls) page.library.importFiles(drop.urls.map(String)) } }
    ColumnLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: Theme.pageTop }
        spacing: 16
        PageHeader {
            squeeze: 100
            Layout.fillWidth: true
            title: App.tr("Library")
            subtitle: App.tr("{n} installed wallpapers").replace("{n}", page.library.total)
            SearchField { id: search; Layout.fillWidth: true; Layout.preferredWidth: 260; delay: 80; placeholderText: App.tr("Search your library…"); onSearched: t => page.library.setQuery(t) }
            DropDown { visible: page.library.collections.length > 0; name: App.tr("Collection"); options: [{value: "", label: App.tr("All Collections")}].concat(page.library.collections.map(c => ({value: c, label: c}))); value: page.library.collection; onPicked: v => page.library.setCollection(v) }
            AppButton { symbol: "import"; text: App.tr("Import"); onClicked: Pick.files(App.tr("Import Wallpapers"), Pick.imageFilter, true, urls => page.library.importFiles(urls)) }
            MenuButton {
                text: App.tr("Library Tools")
                entries: [{id: "rotation", label: App.tr("Wallpaper Rotation…"), icon: "refresh"}]
                    .concat(App.tools.support.slideshows ? [{id: "slideshow", label: App.tr("Create Slideshow…"), icon: "clock"}] : [])
                    .concat(App.tools.support.spanned ? [{id: "monitors", label: App.tr("Per-Monitor Wallpaper…"), icon: "monitor"}] : [])
                    .concat([{id: "duplicates", label: App.tr("Find Duplicates"), icon: "copy"}, {id: "folder", label: App.tr("Open Folder"), icon: "folder"}])
                onPicked: id => ({rotation: () => rotation.open(), slideshow: () => slideshow.open(), monitors: () => monitors.open(), duplicates: () => App.tools.findDuplicates(), folder: () => page.library.openFolder()})[id]()
            }
        }
        ChipRow { Layout.fillWidth: true; name: App.tr("Source"); options: page.library.filters; value: page.library.filter; onPicked: v => page.library.setFilter(v) }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            CardGrid {
                id: grid
                name: App.tr("Library")
                anchors { fill: parent; rightMargin: -gutter }
                focus: true
                visible: count > 0
                model: page.library.rows
                onOpened: index => page.library.open(model.get(index).key)
                onActed: index => page.library.apply(model.get(index).key, 0)
                delegate: ItemCard {
                    id: card
                    required property int index
                    required property string key
                    required property bool favorite
                    required property int count
                    required property var model
                    required title
                    required subtitle
                    required image
                    width: grid.cardWidth
                    badge: model.current ? App.tr("In Use") : ""
                    action: App.tr("Apply")
                    actionSymbol: "check"
                    current: GridView.isCurrentItem && grid.activeFocus
                    onActivated: { grid.currentIndex = index; page.library.open(key) }
                    onTriggered: page.library.apply(key, 0)
                    onContextRequested: position => { menu.card = {key: key, favorite: favorite}; menu.popup(card, position.x, position.y) }
                    overlay: [
                        Rectangle { visible: card.count > 1; x: 8; y: 8; width: n.implicitWidth + 14; height: 22; radius: 11; color: "#cc101116"; Txt { id: n; anchors.centerIn: parent; text: card.count; color: "#eeeff4"; font.pixelSize: 11 } },
                        IconButton { anchors { right: parent.right; top: parent.top; margins: 6 } implicitWidth: 30; implicitHeight: 30; focusPolicy: Qt.NoFocus; visible: card.favorite || card.hot; tint: "#ffffff"; symbolSize: 17; symbol: card.favorite ? "star-filled" : "star"; text: card.favorite ? App.tr("Remove from Favorites") : App.tr("Add to Favorites"); onClicked: page.library.toggleFavorite(card.key); background: Rectangle { radius: 15; color: "#b0101116" } }]
                }
            }
            EmptyState { anchors.fill: parent; visible: grid.count === 0; icon: "library"; title: page.library.total ? App.tr("Nothing Found") : App.tr("Your Library Is Empty"); text: page.library.total ? App.tr("Try another filter.") : App.tr("Install wallpapers from a store, or drop images here to import them."); action: page.library.total ? "" : App.tr("Browse Wallpapers"); onTriggered: App.navigate("kde") }
        }
    }
    PopMenu {
        id: menu
        property var card: ({})
        entries: [{id: "apply", label: App.tr("Set as Wallpaper"), icon: "check"}].concat(App.tools.support.lock ? [{id: "lock", label: App.tr("Set as Lock Screen"), icon: "lock"}] : []).concat([
            {id: "login", label: App.tr("Use for Login Screen"), icon: "user"}, {id: "colors", label: App.tr("Generate App Colors"), icon: "drop"}, {id: "edit", label: App.tr("Edit…"), icon: "edit"},
            {id: "favorite", label: card.favorite ? App.tr("Remove from Favorites") : App.tr("Add to Favorites"), icon: "star"}, {id: "files", label: App.tr("Show in Files"), icon: "folder"}, {id: "uninstall", label: App.tr("Uninstall"), icon: "trash", danger: true}])
        onPicked: id => { const l = page.library, k = card.key; ({apply: () => l.apply(k, 0), lock: () => l.setLockScreen(k, 0), login: () => l.useForLogin(k, 0), colors: () => l.useForColors(k, 0), edit: () => App.tools.edit(k, 0), favorite: () => l.toggleFavorite(k), files: () => l.showInFiles(k, 0), uninstall: () => l.uninstall(k)})[id]() }
    }
    RotationSheet { id: rotation }
    SlideshowSheet { id: slideshow }
    MonitorSheet { id: monitors; variants: false; form: App.tools; title: App.tr("Per-Monitor Wallpaper"); subtitle: App.tr("Choose an image for every connected display. Orbits joins them into one wallpaper for the current layout."); onSaved: list => App.tools.composeMonitors(list.map(r => Object.assign({}, r, {path: r.light}))) }
    DuplicatesSheet {}
}
