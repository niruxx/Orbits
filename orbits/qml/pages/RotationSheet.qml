import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    property var config: ({})
    title: App.tr("Wallpaper Rotation")
    subtitle: App.tr("Runs as a systemd user timer, including while Orbits is closed.")
    preferredWidth: 620
    onAboutToShow: config = App.tools.rotation()
    function put(key, v) { config = Object.assign({}, config, {[key]: v}) }
    Connections { target: App.tools; function onSaved() { sheet.close() } }
    component Flip: Toggle { property string key; checked: !!sheet.config[key]; onToggled: { const v = checked; checked = Qt.binding(() => !!sheet.config[key]); sheet.put(key, v) } }
    Section {
        Layout.fillWidth: true
        SettingRow { first: true; label: App.tr("Change wallpaper automatically"); Flip { key: "enabled"; name: App.tr("Change wallpaper automatically") } }
        SettingRow { label: App.tr("Choose from"); DropDown { name: App.tr("Choose from"); options: [{value: "library", label: App.tr("My Library")}, {value: "bing", label: App.tr("Bing Daily")}, {value: "source", label: App.tr("An Online Source")}]; value: sheet.config.mode; onPicked: v => sheet.put("mode", v) } }
        SettingRow { visible: sheet.config.mode === "library"; label: App.tr("Collection"); DropDown { name: App.tr("Collection"); options: [{value: "", label: App.tr("Everything")}].concat(App.libraryPage.collections.map(c => ({value: c, label: c}))); value: sheet.config.collection; onPicked: v => sheet.put("collection", v) } }
        SettingRow { visible: sheet.config.mode === "library"; label: App.tr("Favorites only"); Flip { key: "favorites"; name: App.tr("Favorites only") } }
        SettingRow { visible: sheet.config.mode === "source"; label: App.tr("Source"); DropDown { name: App.tr("Source"); options: App.tools.sources; value: sheet.config.source; onPicked: v => sheet.put("source", v) } }
        SettingRow { visible: sheet.config.mode === "source"; label: App.tr("Search for"); TextBox { name: App.tr("Search for"); text: sheet.config.query ?? ""; placeholderText: App.tr("Anything"); onTextEdited: sheet.put("query", text) } }
    }
    Section {
        Layout.fillWidth: true
        SettingRow { first: true; label: App.tr("Once a day"); Flip { key: "daily"; name: App.tr("Once a day") } }
        SettingRow { visible: !sheet.config.daily; label: App.tr("Every"); Spin { name: App.tr("Every"); minimum: 1; maximum: 1440; unit: "min"; number: sheet.config.minutes ?? 30; onPicked: n => sheet.put("minutes", n) } }
        SettingRow { visible: App.tools.support.lock; label: App.tr("Also change the lock screen"); Flip { key: "lockscreen"; name: App.tr("Also change the lock screen") } }
    }
    footer: [AppButton { text: App.tr("Change Now"); symbol: "refresh"; onClicked: App.tools.rotateNow(sheet.config) }, Item { Layout.fillWidth: true }, AppButton { kind: "primary"; text: App.tr("Save"); onClicked: App.tools.saveRotation(sheet.config) }]
}
