import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    property string key
    property var parts: []
    preferredWidth: 480
    title: App.tr("Apply “{name}”?").replace("{name}", App.looksPage.nameOf(key))
    subtitle: App.tr("Choose which parts of this Look to apply. Login settings are loaded into the editor for a separate Apply action.")
    Connections { target: App.looksPage; function onApplyRequested(key) { sheet.key = key; sheet.parts = App.looksPage.components(key); sheet.open() } }
    Section { Layout.fillWidth: true; Repeater { model: sheet.parts; SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.label; Toggle { name: modelData.label; checked: modelData.checked; onToggled: sheet.parts[index].checked = checked } } } }
    footer: [Item { Layout.fillWidth: true }, AppButton { text: App.tr("Cancel"); onClicked: sheet.close() }, AppButton { kind: "primary"; text: App.tr("Apply Selected"); onClicked: { App.looksPage.apply(sheet.key, sheet.parts.filter(p => p.checked).map(p => p.id)); sheet.close() } }]
}
