import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    property var data_: ({families: [], pairs: []})
    property var chosen: ["", ""]
    title: App.tr("Compare Fonts & Pairings")
    preferredWidth: 900
    onAboutToShow: { data_ = App.fontsPage.comparison(); chosen = [data_.families[0], data_.families[Math.min(1, data_.families.length - 1)]] }
    RowLayout {
        Layout.fillWidth: true
        TextBox { id: sample; Layout.fillWidth: true; text: "Beautiful typography — The quick brown fox jumps over the lazy dog. 0123456789"; Accessible.name: App.tr("Preview text") }
        Spin { id: sizeBox; name: App.tr("Size"); minimum: 8; maximum: 96; number: 24; unit: "px"; onPicked: n => number = n }
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 16
        Repeater {
            model: 2
            Rectangle {
                id: side
                required property int index
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 210
                radius: Theme.radiusLarge
                color: Theme.surface
                DropDown { x: 14; y: 14; width: parent.width - 28; name: App.tr("Font"); options: sheet.data_.families.map(f => ({value: f, label: f})); value: sheet.chosen[side.index]; onPicked: v => { const c = sheet.chosen.slice(); c[side.index] = v; sheet.chosen = c } }
                FontSample { wrap: true; anchors { fill: parent; margins: 16; topMargin: 64 } size: sizeBox.number; fontSpec: ({family: sheet.chosen[side.index]}); text: sample.text }
            }
        }
    }
    Section {
        Layout.fillWidth: true
        title: App.tr("Heading + Body Pairings")
        subtitle: App.tr("Suggested pairs are examples; missing fonts use fallback until installed from the font browser.")
        Repeater { model: sheet.data_.pairs; SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.heading + " + " + modelData.body; subtitle: modelData.installed ? App.tr("Both installed") : App.tr("Install missing families to see the intended pairing"); AppButton { text: App.tr("Compare"); onClicked: sheet.chosen = [modelData.heading, modelData.body] } } }
    }
}
