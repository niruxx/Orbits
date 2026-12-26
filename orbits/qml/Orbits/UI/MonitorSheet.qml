import QtQuick
import QtQuick.Layouts
import Orbits.Backend

// Choose an image per connected monitor; with `variants`, separate light and dark images.
Sheet {
    id: sheet
    property var form
    property bool variants: true
    property var records: []
    signal saved(var records)
    title: App.tr("Backgrounds by Monitor")
    subtitle: App.tr("Choose images for each connected display. Empty choices use the main image.")
    onAboutToShow: records = form.monitors()
    function put(i, key, path) { const copy = records.slice(); copy[i] = Object.assign({}, copy[i], {[key]: path}); if (!variants) copy[i].dark = copy[i].light = path; records = copy }
    Section {
        Layout.fillWidth: true
        Repeater {
            model: sheet.records.length * (sheet.variants ? 2 : 1)
            SettingRow {
                id: line
                required property int index
                readonly property int monitor: sheet.variants ? Math.floor(index / 2) : index
                readonly property string slotKey: sheet.variants && index % 2 ? "dark" : "light"
                readonly property var record: sheet.records[monitor]
                first: index === 0
                label: record.name + (sheet.variants ? " — " + (slotKey === "dark" ? App.tr("Dark") : App.tr("Light")) : "")
                subtitle: record[slotKey] ? App.fileName(record[slotKey]) : App.tr("Use the main image")
                IconButton { visible: !!line.record[line.slotKey]; symbol: "close"; symbolSize: 16; text: App.tr("Clear"); onClicked: sheet.put(line.monitor, line.slotKey, "") }
                AppButton { text: App.tr("Library…"); onClicked: picker.open() }
                AppButton { text: App.tr("Choose…"); onClicked: Pick.image(sheet.title, f => sheet.put(line.monitor, line.slotKey, decodeURIComponent(f.replace("file://", "")))) }
                LibraryPicker { id: picker; onPicked: path => sheet.put(line.monitor, line.slotKey, path) }
            }
        }
    }
    footer: [Item { Layout.fillWidth: true }, AppButton { text: App.tr("Use This Layout"); kind: "primary"; onClicked: { sheet.saved(sheet.records); sheet.close() } }]
}
