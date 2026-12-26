import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    property string tab: "installed"
    readonly property var boot: App.bootPage
    readonly property var loader: boot.current
    function shown() { boot.shown() }
    function focusSearch() { if (tab === "discover") catalogue.focusSearch() }
    ColumnLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: Theme.pageTop }
        spacing: 16
        PageHeader {
            Layout.fillWidth: true
            title: App.tr("Bootloader Themes")
            subtitle: App.tr("GRUB and rEFInd menus")
            DropDown { visible: options.length > 1; name: App.tr("Bootloader"); options: page.boot.detected.filter(d => d.supported).map(d => ({value: d.id, label: d.name})); value: page.loader?.loaderId; onPicked: v => page.boot.select(v) }
            Segmented { visible: !!page.loader; name: App.tr("View"); options: [{value: "installed", label: App.tr("Installed")}, {value: "discover", label: App.tr("Discover")}]; value: page.tab; onPicked: v => { page.tab = v; if (v === "discover") page.loader.browse.ensureLoaded() } }
            AppButton { visible: !!page.loader; symbol: "import"; text: App.tr("Install File"); onClicked: Pick.file(App.tr("Install Boot Theme"), [App.tr("Theme archives") + " (" + page.loader.filePatterns.join(" ") + ")"], u => page.loader.installFile(u)) }
        }
        Banner { Layout.fillWidth: true; visible: !!page.loader && page.loader.busy !== ""; text: page.loader?.busy ?? ""; icon: "refresh" }
        EmptyState { Layout.fillWidth: true; Layout.fillHeight: true; visible: page.boot.state === "loading" || page.boot.state === "idle"; busy: true; title: App.tr("Looking for Bootloaders…") }
        PageScroll {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: page.boot.state === "none" || (!!page.loader && page.tab === "installed")
            maximum: 1000
            EmptyState { Layout.fillWidth: true; visible: page.boot.state === "none"; icon: "disk"; title: App.tr("No Themeable Bootloader"); text: App.tr("Orbits can theme GRUB and rEFInd.") }
            Section { Layout.fillWidth: true; visible: page.boot.detected.length > 0; title: App.tr("Detected"); Repeater { model: page.boot.detected; SettingRow { required property var modelData; required property int index; first: index === 0; symbol: "disk"; label: modelData.name + (modelData.booted ? " · " + App.tr("in use") : ""); subtitle: modelData.detail } } }
            Section {
                Layout.fillWidth: true
                visible: !!page.loader
                title: App.tr("Themes")
                subtitle: page.loader?.note ?? ""
                titleActions: [AppButton { text: App.tr("Scan"); symbol: "shield"; onClicked: page.loader.scan() }, AppButton { text: App.tr("Restore Default"); onClicked: page.loader.restoreDefault() }]
                SettingRow { first: true; subtitle: page.loader?.summary ?? "" }
                Repeater {
                    model: page.loader?.rows ?? null
                    SettingRow {
                        id: row
                        required property string key
                        required property string title
                        required property string image
                        required property string url
                        required property bool managed
                        required property var model
                        required subtitle
                        label: title + (model.current ? " · " + App.tr("in use") : "")
                        leading: Thumb { implicitWidth: 96; implicitHeight: 56; radius: 6; decode: 320; behind: Theme.surface; source: row.image; fallback: "disk" }
                        IconButton { visible: row.url !== ""; symbol: "external"; text: App.tr("Open Source"); onClicked: App.openUrl(row.url) }
                        IconButton { visible: row.managed; symbol: "trash"; text: App.tr("Remove"); onClicked: page.loader.remove(row.key) }
                        AppButton { text: row.model.current ? App.tr("Reapply") : App.tr("Apply"); enabled: page.loader.busy === ""; onClicked: page.loader.apply(row.key) }
                    }
                }
            }
        }
        Catalogue { id: catalogue; Layout.fillWidth: true; Layout.fillHeight: true; visible: !!page.loader && page.tab === "discover" && page.boot.state === "ready"; browse: page.loader ? page.loader.browse : App.browse("kde") }
    }
}
