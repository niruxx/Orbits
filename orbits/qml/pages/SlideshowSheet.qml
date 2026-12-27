import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    property var frames: []
    title: App.tr("Create Slideshow")
    subtitle: App.tr("Changes the wallpaper through the day. Each image starts at its time.")
    preferredWidth: 680
    onAboutToShow: frames = []
    Connections { target: App.tools; function onSaved() { sheet.close() } }
    function add(path) { const n = frames.length; frames = frames.concat([{path: path, time: String((6 + n * 6) % 24).padStart(2, "0") + ":00"}]) }
    Section {
        Layout.fillWidth: true
        SettingRow { first: true; label: App.tr("Name"); TextBox { id: name; name: App.tr("Name"); text: App.tr("Daily Wallpaper") } }
        SettingRow { label: App.tr("Transition"); Spin { id: transition; name: App.tr("Transition"); minimum: 0; maximum: 3600; unit: "s"; number: 5; onPicked: n => number = n } }
    }
    Section {
        Layout.fillWidth: true
        title: App.tr("Images")
        subtitle: sheet.frames.length ? "" : App.tr("Add at least two images.")
        titleActions: [AppButton { text: App.tr("Library…"); onClicked: picker.open() }, AppButton { text: App.tr("Add Files…"); onClicked: Pick.files(sheet.title, Pick.imageFilter, true, urls => urls.forEach(u => sheet.add(decodeURIComponent(u.replace("file://", ""))))) }]
        Repeater {
            model: sheet.frames
            SettingRow {
                required property var modelData
                required property int index
                first: index === 0
                label: App.fileName(modelData.path)
                leading: Thumb { implicitWidth: 72; implicitHeight: 44; radius: 6; decode: 256; behind: Theme.surface; source: "local:" + modelData.path }
                TextBox { implicitWidth: 84; text: modelData.time; invalid: !/^([01]\d|2[0-3]):[0-5]\d$/.test(text); Accessible.name: App.tr("Start time"); onEditingFinished: { const f = sheet.frames.slice(); f[index] = {path: modelData.path, time: text}; sheet.frames = f } }
                IconButton { symbol: "trash"; text: App.tr("Remove"); onClicked: sheet.frames = sheet.frames.filter((f, i) => i !== index) }
            }
        }
    }
    LibraryPicker { id: picker; onPicked: path => sheet.add(path) }
    footer: [Item { Layout.fillWidth: true }, AppButton { kind: "primary"; enabled: sheet.frames.length > 1; text: App.tr("Create and Apply"); onClicked: App.tools.createSlideshow(name.text, transition.number, sheet.frames) }]
}
