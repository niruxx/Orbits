import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    property var config: ({weekdays: {}, choices: []})
    title: App.tr("Schedule Looks")
    subtitle: App.tr("Uses systemd user services, including while Orbits is closed. Applies desktop settings only; login changes always require the login editor.")
    onAboutToShow: config = App.looksPage.schedule()
    function put(k, v) { config = Object.assign({}, config, {[k]: v}) }
    component Pick_: DropDown { property string key; options: sheet.config.choices; value: sheet.config[key]; onPicked: v => sheet.put(key, v) }
    component Time: TextBox { property string key; implicitWidth: 90; text: sheet.config[key] ?? ""; invalid: !/^([01]\d|2[0-3]):[0-5]\d$/.test(text); onTextEdited: sheet.config[key] = text }
    Section {
        Layout.fillWidth: true
        SettingRow { first: true; label: App.tr("Enable scheduled Looks"); Toggle { name: App.tr("Enable scheduled Looks"); checked: !!sheet.config.enabled; onToggled: sheet.config.enabled = checked } }
        SettingRow { label: App.tr("Schedule type"); Segmented { name: App.tr("Schedule type"); options: [{value: "daynight", label: App.tr("Day / Night")}, {value: "weekday", label: App.tr("By Weekday")}]; value: sheet.config.mode; onPicked: v => sheet.put("mode", v) } }
    }
    Section {
        Layout.fillWidth: true
        visible: sheet.config.mode === "daynight"
        subtitle: App.tr("Uses your desktop's local time. Start times may cross midnight.")
        SettingRow { first: true; label: App.tr("Day Look"); Pick_ { key: "day"; name: App.tr("Day Look") } }
        SettingRow { label: App.tr("Day starts (HH:MM)"); Time { key: "day_start"; name: App.tr("Day starts (HH:MM)") } }
        SettingRow { label: App.tr("Night Look"); Pick_ { key: "night"; name: App.tr("Night Look") } }
        SettingRow { label: App.tr("Night starts (HH:MM)"); Time { key: "night_start"; name: App.tr("Night starts (HH:MM)") } }
    }
    Section {
        Layout.fillWidth: true
        visible: sheet.config.mode === "weekday"
        Repeater { model: [App.tr("Monday"), App.tr("Tuesday"), App.tr("Wednesday"), App.tr("Thursday"), App.tr("Friday"), App.tr("Saturday"), App.tr("Sunday")]; SettingRow { required property string modelData; required property int index; first: index === 0; label: modelData; DropDown { name: modelData; options: sheet.config.choices; value: sheet.config.weekdays[index] ?? ""; onPicked: v => sheet.put("weekdays", Object.assign({}, sheet.config.weekdays, {[index]: v})) } } }
    }
    footer: [Item { Layout.fillWidth: true }, AppButton { kind: "primary"; text: App.tr("Save Schedule"); onClicked: { const c = Object.assign({}, sheet.config); delete c.choices; App.looksPage.saveSchedule(c) } }]
}
