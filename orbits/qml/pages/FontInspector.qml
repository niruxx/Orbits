import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    readonly property var fonts: App.fontsPage
    readonly property var info: fonts.inspector
    property var axes: ({})
    property var features: ({})
    property int file: 0
    property var glyphs: ({rows: [], total: 0, page: 0, more: false})
    title: info.family ?? ""
    subtitle: info.status ?? ""
    preferredWidth: 860
    readonly property var spec: ({path: info.path, face: info.face, variations: axes, features: Object.keys(features).filter(k => features[k]).map(k => features[k] === "on" ? k : "-" + k)})
    function glyphPage(p) { glyphs = fonts.glyphs(query.text, p) }
    Connections {
        target: sheet.fonts
        function onInspectRequested() { sheet.file = 0; sheet.open() }
        function onInspected() { const a = {}; for (const x of sheet.info.axes) a[x.tag] = x.value; sheet.axes = a; sheet.features = {}; sheet.glyphPage(0) }
    }
    RowLayout {
        Layout.fillWidth: true
        visible: (sheet.info.files ?? []).length > 1 || sheet.info.faces > 1
        DropDown { name: App.tr("Font File"); Layout.fillWidth: true; visible: (sheet.info.files ?? []).length > 1; options: (sheet.info.files ?? []).map((f, i) => ({value: i, label: f})); value: sheet.file; onPicked: v => { sheet.file = v; sheet.fonts.loadFace(v, 0) } }
        DropDown { name: App.tr("Font Face"); visible: sheet.info.faces > 1; options: Array.from({length: sheet.info.faces}, (_, i) => ({value: i, label: App.tr("Face {number}").replace("{number}", i + 1)})); value: sheet.info.face; onPicked: v => sheet.fonts.loadFace(sheet.file, v) }
    }
    TextBox { id: sampleText; Layout.fillWidth: true; text: "The quick brown fox jumps over the lazy dog. 0123456789"; Accessible.name: App.tr("Preview text") }
    FontSample { Layout.fillWidth: true; Layout.minimumHeight: 60; wrap: true; size: 30; fontSpec: sheet.info.ready ? sheet.spec : ({}); text: sampleText.text }
    Section {
        Layout.fillWidth: true
        visible: (sheet.info.axes ?? []).length > 0
        title: App.tr("Variable Font Axes")
        Repeater {
            model: sheet.info.axes ?? []
            SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.name + " (" + modelData.tag + ")"; Txt { muted: true; text: Number(range.value).toFixed(range.stepSize < 1 ? 2 : 0) } Range { id: range; name: parent.parent.label ?? ""; from: modelData.min; to: modelData.max; stepSize: modelData.max - modelData.min > 20 ? 1 : 0.01; value: modelData.value; onMoved: sheet.axes = Object.assign({}, sheet.axes, {[modelData.tag]: value}) } }
        }
    }
    Section {
        Layout.fillWidth: true
        visible: (sheet.info.features ?? []).length > 0
        title: App.tr("OpenType Features")
        Flow {
            Layout.fillWidth: true
            Layout.margins: 12
            spacing: 8
            Repeater {
                model: sheet.info.features ?? []
                Chip { required property string modelData; readonly property string mode: sheet.features[modelData] ?? ""; text: modelData + (mode === "on" ? " +" : mode === "off" ? " −" : ""); checked: mode !== ""; Accessible.description: App.tr("Switches between default, on and off"); onClicked: sheet.features = Object.assign({}, sheet.features, {[modelData]: mode === "" ? "on" : mode === "on" ? "off" : ""}) }
            }
        }
    }
    Section {
        Layout.fillWidth: true
        title: App.tr("Glyph Map")
        subtitle: App.tr("Click a character to copy it. Only characters present in this font are listed.")
        titleActions: SearchField { id: query; implicitWidth: 250; placeholderText: App.tr("Character, name or U+ code"); onSearched: sheet.glyphPage(0) }
        Flow {
            Layout.fillWidth: true
            Layout.margins: 12
            spacing: 6
            Repeater {
                model: sheet.glyphs.rows
                T.Button {
                    id: glyph
                    required property var modelData
                    implicitWidth: 46; implicitHeight: 46
                    Accessible.name: modelData.name
                    onClicked: sheet.fonts.copy(modelData.character)
                    contentItem: Txt { text: glyph.modelData.character; font.pixelSize: 21; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    background: Rectangle { radius: 6; color: glyph.hovered ? Theme.hover : Theme.clear(Theme.hover); FocusRing { target: glyph } }
                    Tip { text: glyph.modelData.name; shown: glyph.hovered }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 10
            Txt { Layout.fillWidth: true; muted: true; text: App.tr("{n} characters · page {p}").replace("{n}", sheet.glyphs.total).replace("{p}", sheet.glyphs.page + 1) }
            AppButton { text: App.tr("Previous"); enabled: sheet.glyphs.page > 0; onClicked: sheet.glyphPage(sheet.glyphs.page - 1) }
            AppButton { text: App.tr("Next"); enabled: sheet.glyphs.more; onClicked: sheet.glyphPage(sheet.glyphs.page + 1) }
        }
    }
    Section { Layout.fillWidth: true; title: App.tr("License"); SettingRow { first: true; subtitle: sheet.info.license ?? "" } }
    footer: [Item { Layout.fillWidth: true }, Repeater { model: sheet.fonts.roles; AppButton { required property var modelData; enabled: !!sheet.info.ready; text: App.tr("Use as {name}").replace("{name}", modelData.title); onClicked: sheet.fonts.applyInspected(modelData.id, sheet.axes) } }]
}
