import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    readonly property var tools: App.tools
    title: App.tr("Edit Wallpaper")
    subtitle: App.tr("Saves a new wallpaper; the original is kept.")
    preferredWidth: 860
    property var values: ({left: 0, top: 0, right: 100, bottom: 100, blur: 0, dim: 0, tintAmount: 0, tint: "#000000"})
    function put(key, v) { values = Object.assign({}, values, {[key]: v}); tools.preview(values) }
    Connections { target: sheet.tools; function onEditorChanged() { if (!sheet.opened) { sheet.values = {left: 0, top: 0, right: 100, bottom: 100, blur: 0, dim: 0, tintAmount: 0, tint: "#000000"}; sheet.open() } } function onSaved() { sheet.close() } }
    Thumb { Layout.fillWidth: true; Layout.preferredHeight: Math.min(sheet.width * 0.45, 380); decode: 1280; fillMode: Image.PreserveAspectFit; source: sheet.tools.editorPreview }
    Section {
        Layout.fillWidth: true
        Repeater {
            model: [["left", App.tr("Crop from left"), 0, 95, "%"], ["right", App.tr("Crop to right"), 5, 100, "%"], ["top", App.tr("Crop from top"), 0, 95, "%"], ["bottom", App.tr("Crop to bottom"), 5, 100, "%"], ["blur", App.tr("Blur"), 0, 100, "px"], ["dim", App.tr("Dim"), 0, 90, "%"], ["tintAmount", App.tr("Tint strength"), 0, 100, "%"]]
            SettingRow {
                id: line
                required property var modelData
                required property int index
                first: index === 0
                label: modelData[1]
                Txt { muted: true; text: Math.round(range.value) + " " + line.modelData[4] }
                Range { id: range; name: line.label; from: line.modelData[2]; to: line.modelData[3]; stepSize: 1; value: sheet.values[line.modelData[0]]; onMoved: { const v = value; value = Qt.binding(() => sheet.values[line.modelData[0]]); sheet.put(line.modelData[0], v) } }
            }
        }
        SettingRow { label: App.tr("Tint color"); ColorButton { name: App.tr("Tint color"); value: sheet.values.tint; onPicked: c => sheet.put("tint", c) } }
    }
    footer: [Item { Layout.fillWidth: true }, AppButton { text: App.tr("Cancel"); onClicked: sheet.close() }, AppButton { kind: "primary"; text: App.tr("Save and Apply"); enabled: sheet.values.right > sheet.values.left && sheet.values.bottom > sheet.values.top; onClicked: sheet.tools.saveEdited(sheet.values) }]
}
