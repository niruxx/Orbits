import QtQuick
import QtQuick.Layouts
import Orbits.Backend

ColumnLayout {
    id: box
    property var records: []
    property var form
    spacing: 10
    Repeater {
        model: box.records
        RowLayout {
            required property var modelData
            Layout.fillWidth: true
            ColumnLayout { Layout.fillWidth: true; spacing: 1; Txt { text: modelData.name; font.weight: Font.Medium } Txt { text: modelData.host; muted: true; font.pixelSize: 13 } }
            IconButton { symbol: "trash"; text: App.tr("Remove Trusted Publisher"); onClicked: box.form.removePublisher(modelData.key) }
        }
    }
    GridLayout {
        Layout.fillWidth: true
        columns: width > 620 ? 4 : 1
        columnSpacing: 8
        rowSpacing: 8
        TextBox { id: host; Layout.fillWidth: true; placeholderText: App.tr("Hostname") }
        TextBox { id: name; Layout.fillWidth: true; placeholderText: App.tr("Publisher name") }
        TextBox { id: key; Layout.fillWidth: true; placeholderText: App.tr("Minisign public key") }
        AppButton { text: App.tr("Trust Key"); enabled: host.text && name.text && key.text; onClicked: if (box.form.addPublisher(host.text, name.text, key.text)) key.text = "" }
    }
}
