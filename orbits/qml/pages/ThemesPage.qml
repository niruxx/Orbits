import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    property string tab: "installed"
    readonly property var themes: App.theme(pageId)
    function shown() { themes.shown(); if (tab === "discover") themes.browse.ensureLoaded() }
    function refresh() { tab === "discover" ? themes.browse.reload() : themes.rescan() }
    function focusSearch() { if (tab === "discover") catalogue.focusSearch() }
    onTabChanged: shown()
    Connections { target: page.themes; function onChanged() { if (page.themes.highlight) { page.tab = "installed"; grid.mark = page.themes.highlight } } function onExportRequested(name) { Pick.folder(App.tr("Export Terminal Colors"), f => page.themes.exportTerminal(name, f)) } }
    ColumnLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: Theme.pageTop }
        spacing: 16
        PageHeader {
            Layout.fillWidth: true
            title: page.themes.title
            subtitle: page.themes.subtitle
            Segmented { name: App.tr("View"); options: [{value: "installed", label: App.tr("Installed")}, {value: "discover", label: App.tr("Discover")}]; value: page.tab; onPicked: v => page.tab = v }
            AppButton { symbol: "import"; text: App.tr("Install File"); onClicked: Pick.file(App.tr("Install from File"), [page.themes.title + " (" + page.themes.filePatterns.join(" ") + ")"], u => page.themes.installFile(u)) }
            MenuButton { text: App.tr("More"); entries: [{id: "rescan", label: App.tr("Rescan"), icon: "refresh"}].concat(page.themes.canRestore ? [{id: "default", label: App.tr("Restore Default"), icon: "undo"}] : []); onPicked: id => id === "rescan" ? page.themes.rescan() : page.themes.restoreDefault() }
        }
        Banner { Layout.fillWidth: true; visible: page.themes.busy !== ""; text: page.themes.busy; icon: "refresh" }
        Repeater { model: page.themes.notices; Banner { required property var modelData; Layout.fillWidth: true; text: modelData.text; warning: modelData.warning; action: modelData.action; onTriggered: page.themes.notice(modelData.id) } }
        Catalogue { id: catalogue; Layout.fillWidth: true; Layout.fillHeight: true; visible: page.tab === "discover"; browse: page.themes.browse; subtitle: "" }
        ColumnLayout {
            visible: page.tab === "installed"
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14
            RowLayout {
                Layout.fillWidth: true
                spacing: 20
                ColumnLayout { Layout.fillWidth: true; spacing: 3; Txt { Layout.fillWidth: true; text: page.themes.summary; font.weight: Font.Medium } Txt { Layout.fillWidth: true; visible: text !== ""; text: page.themes.note; muted: true; font.pixelSize: 13; wrapMode: Text.Wrap } }
                RowLayout { visible: page.themes.libadwaita.supported; spacing: 10; Txt { text: App.tr("Theme libadwaita apps") } Toggle { name: App.tr("Theme libadwaita apps"); checked: page.themes.libadwaita.active; onToggled: { const v = checked; checked = Qt.binding(() => page.themes.libadwaita.active); page.themes.setLibadwaita(v) } } }
            }
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true
                CardGrid {
                    id: grid
                    name: page.themes.title
                    property string mark
                    anchors { fill: parent; rightMargin: -gutter }
                    focus: true
                    itemWidth: 250
                    ratio: 1.75
                    model: page.themes.rows
                    onMarkChanged: Qt.callLater(() => { for (let i = 0; i < count; i++) if (model.get(i).name === mark) { currentIndex = i; positionViewAtIndex(i, GridView.Contain); forceActiveFocus() } })
                    onOpened: index => page.themes.apply(model.get(index).name)
                    delegate: ItemCard {
                        id: card
                        required property int index
                        required property string name
                        required property var samples
                        required property var swatches
                        required property var actions
                        required property var model
                        required title
                        required subtitle
                        required image
                        width: grid.cardWidth
                        fallback: ({"theme-shell": "panel", "theme-sounds": "sound", "theme-plymouth": "power", "theme-terminal": "terminal", "theme-icons": "icons", "theme-cursors": "cursor"})[page.pageId] ?? "window"
                        ratio: grid.ratio
                        badge: model.current ? App.tr("In Use") : ""
                        action: model.current ? "" : page.pageId === "theme-terminal" ? App.tr("Export") : App.tr("Apply")
                        actionSymbol: "check"
                        current: GridView.isCurrentItem && grid.activeFocus
                        onActivated: grid.currentIndex = index
                        onTriggered: page.themes.apply(name)
                        onContextRequested: position => { more.popup(card, position.x, position.y) }
                        overlay: [
                            Loader { anchors.fill: parent; active: card.samples.length > 0 || card.swatches.length > 0; sourceComponent: ThemeSample { samples: card.samples; swatches: card.swatches } },
                            IconButton { anchors { right: parent.right; top: parent.top; margins: 6 } visible: card.actions.length > 0 && (card.hot || more.opened); focusPolicy: Qt.NoFocus; implicitWidth: 30; implicitHeight: 30; symbol: "more"; text: App.tr("Theme Actions"); tint: "#ffffff"; onClicked: more.popup(this, 0, 34); background: Rectangle { radius: 15; color: "#b0101116" } PopMenu { id: more; entries: card.actions; onPicked: id => page.themes.action(card.name, id) } }]
                    }
                }
                EmptyState { anchors.fill: parent; visible: grid.count === 0; icon: "palette"; title: App.tr("Nothing Installed"); text: App.tr("Find something you like in Discover, or install a file."); action: App.tr("Discover"); onTriggered: page.tab = "discover" }
            }
        }
    }
}
