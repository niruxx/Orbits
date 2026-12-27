import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var browse: App.browse(pageId)
    function shown() { browse.ensureLoaded() }
    function refresh() { browse.reload() }
    function focusSearch() { search.forceActiveFocus() }
    ColumnLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: Theme.pageTop }
        spacing: 16
        PageHeader {
            squeeze: 140
            Layout.fillWidth: true
            title: page.browse.title
            subtitle: page.browse.subtitle
            SearchField { id: search; Layout.fillWidth: true; Layout.preferredWidth: 300; placeholderText: App.tr("Search {name}…").replace("{name}", page.browse.title); onSearched: t => page.browse.setQuery(t) }
            DropDown { visible: page.browse.sorts.length > 1; name: App.tr("Sort by"); options: page.browse.sorts; value: page.browse.sort; onPicked: v => page.browse.setSort(v) }
            IconButton { outlined: true; symbol: "refresh"; text: App.tr("Refresh (F5)"); onClicked: page.browse.reload() }
        }
        Banner { Layout.fillWidth: true; visible: page.browse.offline; icon: "wifi-off"; text: App.tr("You are offline — showing a cached catalogue") }
        TextBox { id: sampleText; Layout.fillWidth: true; Layout.maximumWidth: 480; placeholderText: App.tr("Type your own preview text…") }
        ChipRow { Layout.fillWidth: true; visible: options.length > 0; name: App.tr("Category"); options: page.browse.categories; value: page.browse.category; onPicked: v => page.browse.setCategory(v) }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            CardGrid {
                id: grid
                name: page.browse.title
                anchors { fill: parent; rightMargin: -gutter }
                focus: true
                visible: count > 0
                itemWidth: 320
                cellHeight: 172
                model: page.browse.rows
                onOpened: index => page.browse.openDetail(model.get(index).key)
                onNearEnd: page.browse.loadMore()
                footer: Item { width: grid.width; height: 56; Spinner { anchors.centerIn: parent; visible: page.browse.loadingMore; size: 26 } }
                delegate: Rectangle {
                    id: card
                    required property int index
                    required property string key
                    required property string title
                    required property string author
                    required property string sample
                    required property string fontKey
                    required property bool installed
                    required property bool busy
                    required property real progress
                    width: grid.cellWidth - grid.gap
                    height: 154
                    radius: Theme.radiusLarge
                    color: Theme.surface
                    border { width: GridView.isCurrentItem && grid.activeFocus ? 2 : 1; color: GridView.isCurrentItem && grid.activeFocus ? Theme.accent : hover.hovered ? Theme.mix(Theme.surface, Theme.text, 0.25) : Theme.dark ? "transparent" : Theme.divider }
                    Accessible.role: Accessible.ListItem
                    Accessible.name: title + ", " + author
                    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
                    TapHandler { onTapped: { grid.currentIndex = card.index; page.browse.openDetail(card.key) } }
                    FontSample { x: 18; y: 14; width: parent.width - 36; height: 40; size: 26; fontSpec: ({item: card.fontKey}); text: sampleText.text || card.title }
                    FontSample { x: 18; y: 58; width: parent.width - 36; height: 26; size: 13; color: Theme.muted; visible: card.fontKey !== ""; fontSpec: ({item: card.fontKey}); text: sampleText.text ? card.title : card.sample }
                    RowLayout {
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 18; rightMargin: 12; bottomMargin: 10 }
                        spacing: 8
                        ColumnLayout { Layout.fillWidth: true; spacing: 1; Txt { Layout.fillWidth: true; text: card.title; font.weight: Font.DemiBold } Txt { Layout.fillWidth: true; text: card.author; muted: true; font.pixelSize: 12 } }
                        ProgressLine { visible: card.busy; implicitWidth: 70; value: card.progress }
                        Icon { visible: card.installed; name: "check"; size: 18; color: Theme.success }
                        IconButton { visible: !card.installed && !card.busy; symbol: "download"; text: App.tr("Install"); onClicked: page.browse.install(card.key) }
                    }
                }
            }
            EmptyState {
                anchors.fill: parent
                visible: grid.count === 0 && page.browse.state !== "idle"
                busy: page.browse.state === "loading"
                icon: page.browse.state === "error" ? "wifi-off" : "search"
                title: busy ? App.tr("Loading…") : page.browse.state === "error" ? App.tr("Couldn't Load Fonts") : App.tr("No Fonts Found")
                text: busy ? "" : page.browse.state === "error" ? page.browse.error : App.tr("Try another search or category.")
                action: page.browse.state === "error" ? App.tr("Try Again") : ""
                onTriggered: page.browse.reload()
            }
        }
    }
    Sheet {
        id: sheet
        property string key
        property var info: ({})
        property bool installed: false
        property real progress: 0
        property bool busy: false
        function load() { info = page.browse.detail(key); for (let i = 0; i < page.browse.rows.count; i++) { const r = page.browse.rows.get(i); if (r.key === key) { installed = r.installed; busy = r.busy; progress = r.progress } } }
        title: info.family ?? ""
        subtitle: info.meta ?? ""
        preferredWidth: 760
        Connections { target: page.browse; function onDetailRequested(key) { sheet.key = key; sheet.load(); own.text = sheet.info.sample ?? ""; sheet.open() } function onChanged() { if (sheet.opened) sheet.load() } }
        TextBox { id: own; Layout.fillWidth: true; placeholderText: App.tr("Type to preview…") }
        Repeater { model: [40, 28, 18, 12]; FontSample { required property int modelData; Layout.fillWidth: true; wrap: true; size: modelData; fontSpec: ({item: sheet.info.font}); text: own.text } }
        FontSample { Layout.fillWidth: true; size: 16; color: Theme.muted; fontSpec: ({item: sheet.info.font}); text: "ABCDEFGHIJKLMNOPQRSTUVWXYZ\nabcdefghijklmnopqrstuvwxyz\n0123456789 !?&@#%(){}" }
        footer: [
            AppButton { visible: !!sheet.info.url; kind: "flat"; symbol: "external"; text: App.tr("Open in Browser"); onClicked: App.openUrl(sheet.info.url) },
            Item { Layout.fillWidth: true },
            ProgressLine { visible: sheet.busy; implicitWidth: 160; value: sheet.progress },
            AppButton { visible: sheet.installed && !sheet.busy; symbol: "trash"; text: App.tr("Uninstall"); onClicked: page.browse.uninstall(sheet.key) },
            FontApply { visible: sheet.installed && !sheet.busy; family: sheet.info.families?.[0] ?? ""; entryKey: sheet.key },
            AppButton { visible: !sheet.installed && !sheet.busy; kind: "primary"; symbol: "download"; text: App.tr("Install"); onClicked: page.browse.install(sheet.key) }]
    }
}
