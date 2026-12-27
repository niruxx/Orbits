import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var fonts: App.fontsPage
    function shown() { fonts.shown() }
    function refresh() { fonts.rescan() }
    function focusSearch() { list.positionViewAtBeginning(); if (searchItem) searchItem.forceActiveFocus() }
    property SearchField searchItem
    DropArea { anchors.fill: parent; onDropped: drop => { if (drop.hasUrls) page.fonts.importFiles(drop.urls.map(String)) } }
    ListView {
        id: list
        anchors.fill: parent
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        reuseItems: true
        bottomMargin: 32
        model: page.fonts.familyRows
        T.ScrollBar.vertical: Bar { topPadding: 72 }
        SmoothWheel { view: list }
        header: ColumnLayout {
            z: 3
            x: Theme.margin
            width: list.width - Theme.margin * 2
            spacing: 26
            PageHeader {
                pin: list
                Layout.fillWidth: true
                Layout.topMargin: Theme.pageTop
                title: App.tr("My Fonts")
                subtitle: App.tr("Manage and apply fonts")
                AppButton { symbol: "import"; text: App.tr("Import"); onClicked: Pick.files(App.tr("Import Fonts"), [App.tr("Fonts and ZIP archives") + " (*.ttf *.otf *.ttc *.otc *.zip)"], true, urls => page.fonts.importFiles(urls)) }
                AppButton { symbol: "compare"; text: App.tr("Compare"); onClicked: compare.open() }
                IconButton { outlined: true; symbol: "settings"; text: App.tr("Emoji, Hinting and Substitutions"); onClicked: rules.open() }
                IconButton { outlined: true; symbol: "refresh"; text: App.tr("Rescan Fonts"); onClicked: page.fonts.rescan() }
            }
            Section {
                Layout.fillWidth: true
                title: App.tr("Desktop Fonts")
                subtitle: App.tr("Applied instantly to your session.")
                Repeater { model: page.fonts.roles; SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.title; FontButton { name: modelData.title; value: modelData.value; monospaced: modelData.id === "monospace"; onClicked: {} onPicked: f => page.fonts.setRole(modelData.id, App.parseFont(f)) } } }
                Repeater {
                    model: page.fonts.rendering
                    SettingRow {
                        id: line
                        required property var modelData
                        label: modelData.label
                        Spin { visible: line.modelData.type === "spin"; name: line.label; minimum: 0.5; maximum: 3; step: 0.05; decimals: 2; number: visible ? line.modelData.value : 1; onPicked: n => page.fonts.setRendering(line.modelData.key, n) }
                        DropDown { visible: line.modelData.type === "choice"; name: line.label; options: line.modelData.choices ?? []; value: line.modelData.value; onPicked: v => page.fonts.setRendering(line.modelData.key, v) }
                    }
                }
            }
            Section {
                Layout.fillWidth: true
                title: App.tr("Installed with Orbits")
                subtitle: page.fonts.total ? "" : App.tr("No fonts installed yet. Browse Google Fonts or Nerd Fonts, or drop font files here.")
                titleActions: [
                    DropDown { visible: page.fonts.collections.length > 0; name: App.tr("Collection"); options: [{value: "", label: App.tr("All Fonts")}].concat(page.fonts.collections.map(c => ({value: c, label: c}))); value: page.fonts.collection; onPicked: v => page.fonts.setCollection(v) },
                    AppButton { text: App.tr("Get More Fonts"); onClicked: App.navigate("google-fonts") }]
                Repeater {
                    model: page.fonts.installedRows
                    SettingRow {
                        id: entry
                        required property string key
                        required property string title
                        required property string family
                        required property string path
                        required property bool fontEnabled
                        required property var actions
                        required property int index
                        required subtitle
                        first: index === 0
                        label: title
                        leading: FontSample { implicitWidth: 56; implicitHeight: 36; size: 22; center: true; fontSpec: ({path: entry.path}); text: "Aa" }
                        Toggle { name: App.tr("Enable for Your User"); checked: entry.fontEnabled; onToggled: { const v = checked; checked = Qt.binding(() => entry.fontEnabled); page.fonts.setEnabled(entry.key, v) } }
                        FontApply { kind: "normal"; family: entry.family; entryKey: entry.key }
                        MenuButton { text: App.tr("Font Actions"); entries: entry.actions; onPicked: id => { if (id === "collections") { collections.key = entry.key; names.text = page.fonts.collectionsOf(entry.key); collections.open() } else page.fonts.action(entry.key, id) } }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout { Layout.fillWidth: true; spacing: 3; Txt { Layout.fillWidth: true; text: App.tr("All Fonts on This System"); font { pixelSize: Theme.heading; weight: Font.DemiBold } } Txt { muted: true; font.pixelSize: 13; text: App.tr("{n} font families available").replace("{n}", page.fonts.familyCount) } }
                SearchField { id: search; implicitWidth: 260; delay: 120; placeholderText: App.tr("Filter fonts…"); onSearched: t => page.fonts.setQuery(t); Component.onCompleted: page.searchItem = search; Connections { target: page.fonts; function onChanged() { if (!search.activeFocus) search.text = page.fonts.query } } }
            }
            Item { implicitHeight: 4 }
        }
        delegate: Item {
            id: row
            required property string title
            required property int index
            width: list.width
            height: 54
            Rectangle { x: Theme.margin; width: parent.width - 2 * x; height: 1; color: Theme.divider; visible: row.index > 0 }
            RowLayout {
                anchors { fill: parent; leftMargin: Theme.margin + 4; rightMargin: Theme.margin + 4 }
                spacing: 12
                Txt { Layout.preferredWidth: Math.min(260, row.width * 0.35); text: row.title }
                FontSample { Layout.fillWidth: true; Layout.preferredHeight: 34; size: 16; color: Theme.muted; fontSpec: ({family: row.title}); text: App.tr("The quick brown fox") }
                IconButton { symbol: "info"; text: App.tr("Font Details & Glyph Map"); onClicked: page.fonts.inspectFamily(row.title) }
                FontApply { kind: "normal"; family: row.title }
            }
        }
        footer: EmptyState { width: list.width; visible: list.count === 0; height: visible ? implicitHeight : 0; icon: "search"; title: App.tr("No Matching Fonts") }
    }
    Sheet {
        id: collections
        property string key
        title: App.tr("Font Collections")
        subtitle: App.tr("Separate collection names with commas.")
        preferredWidth: 440
        TextBox { id: names; name: App.tr("Collections"); Layout.fillWidth: true; onAccepted: save.click() }
        footer: [Item { Layout.fillWidth: true }, AppButton { id: save; kind: "primary"; text: App.tr("Save"); onClicked: { page.fonts.saveCollections(collections.key, names.text); collections.close() } }]
    }
    FontInspector {}
    FontCompare { id: compare }
    FontRules { id: rules }
}
