import QtQuick
import QtQuick.Layouts
import Orbits.Backend

SettingRow {
    id: row
    property var spec
    property var form
    readonly property var value: spec.key ? form.values[spec.key] : undefined
    readonly property string kind: spec.type
    function set(v) { form.setValue(spec.key, v) }
    label: spec.label
    subtitle: {
        if (kind === "button" && value) return value
        if (kind === "status") return value ?? ""
        if (kind === "folder") return value ?? ""
        if (kind === "image") return value ? App.fileName(value) : spec.subtitle
        return spec.subtitle
    }
    leading: Thumb { visible: row.kind === "image" && !!row.value; implicitWidth: 72; implicitHeight: 44; radius: 6; decode: 256; behind: Theme.surface; fillMode: row.spec.logo ? Image.PreserveAspectFit : Image.PreserveAspectCrop; source: visible ? "local:" + row.value : "" }

    Loader {
        active: true
        sourceComponent: ({"switch": toggle, "spin": spin, "slider": slider, "choice": choice, "text": textBox, "color": colorBox, "image": image, "font": fontBox,
                           "button": button, "status": status, "swatches": swatches, "secret": secret, "folder": folder, "monitors": monitors, "themes": themes, "publishers": publishers})[row.kind] ?? null
        Layout.preferredWidth: row.kind === "themes" || row.kind === "publishers" ? row.width - 32 : -1
    }
    Component { id: toggle; Toggle { name: row.label; checked: !!row.value; onToggled: { const v = checked; checked = Qt.binding(() => !!row.value); row.set(v) } } }
    Component { id: spin; Spin { name: row.label; minimum: row.spec.min; maximum: row.spec.max; step: row.spec.step ?? 1; decimals: row.spec.decimals ?? 0; unit: row.spec.unit ?? ""; number: Number(row.value ?? 0); onPicked: n => row.set(n) } }
    Component {
        id: slider
        RowLayout {
            spacing: 10
            Txt { muted: true; font.pixelSize: 13; text: Number(range.value).toLocaleString(Qt.locale(), "f", row.spec.decimals ?? 0) + (row.spec.unit ? " " + row.spec.unit : "") }
            Range { id: range; name: row.label; from: row.spec.min; to: row.spec.max; stepSize: row.spec.step ?? 1; value: Number(row.value ?? 0); onMoved: { const v = value; value = Qt.binding(() => Number(row.value ?? 0)); row.set(v) } }
        }
    }
    Component { id: choice; DropDown { name: row.label; options: row.spec.choices; value: row.value; onPicked: v => row.set(v); implicitWidth: 220 } }
    Component { id: textBox; TextBox { id: input; Component.onCompleted: text = row.value ?? ""; Accessible.name: row.label; onEditingFinished: if (text !== (row.value ?? "")) row.set(text); onTextEdited: live.restart(); Timer { id: live; interval: 400; onTriggered: row.set(input.text) } Connections { target: row; function onValueChanged() { if (!input.activeFocus) input.text = row.value ?? "" } } } }
    Component {
        id: colorBox
        RowLayout {
            spacing: 8
            IconButton { visible: !!row.spec.optional && !!row.value; symbol: "close"; symbolSize: 16; text: App.tr("Use Default"); onClicked: row.set("") }
            ColorButton { name: row.label; value: row.value ?? ""; onPicked: c => row.set(c) }
        }
    }
    Component { id: fontBox; FontButton { name: row.label; value: row.value ?? ""; onPicked: f => row.set(f) } }
    Component { id: button; AppButton { text: row.spec.button ?? App.tr("Use"); busy: !!row.form.values[(row.spec.key ?? "") + ".busy"]; enabled: !busy; Accessible.name: row.label + ": " + text; onClicked: row.form.trigger(row.spec.action) } }
    Component { id: status; IconButton { visible: !!row.spec.action; symbol: "refresh"; text: App.tr("Refresh"); onClicked: row.form.trigger(row.spec.action) } }
    Component { id: swatches; Swatches { options: row.spec.choices; value: row.value; onPicked: v => row.set(v) } }
    Component {
        id: secret
        RowLayout {
            spacing: 8
            TextBox { id: field; echoMode: TextInput.Password; Accessible.name: row.label; placeholderText: row.value ? App.tr("Saved — type to replace") : App.tr("Not set"); onAccepted: { row.set(text); text = "" } }
            AppButton { visible: field.text !== ""; text: App.tr("Save"); kind: "primary"; onClicked: { row.set(field.text); field.text = "" } }
            IconButton { visible: !!row.value && field.text === ""; symbol: "trash"; text: App.tr("Remove"); onClicked: row.set("") }
        }
    }
    Component {
        id: folder
        RowLayout {
            spacing: 8
            IconButton { symbol: "folder"; text: App.tr("Open Folder"); onClicked: App.openPath(row.value) }
            IconButton { visible: row.value !== row.spec.default; symbol: "undo"; text: App.tr("Use Default Location"); onClicked: row.set(row.spec.default) }
            AppButton { text: App.tr("Change…"); onClicked: Pick.folder(row.label, f => row.set(f)) }
        }
    }
    Component {
        id: image
        RowLayout {
            spacing: 8
            IconButton { visible: !!row.value; symbol: "close"; symbolSize: 16; text: App.tr("Clear"); onClicked: row.set("") }
            AppButton { visible: !row.spec.logo; text: App.tr("Library…"); onClicked: libraryPicker.open() }
            AppButton { text: App.tr("Choose…"); onClicked: Pick.file(row.label, Pick.logoFilter, f => row.set(f)) }
            LibraryPicker { id: libraryPicker; onPicked: path => row.set(path) }
        }
    }
    Component {
        id: monitors
        RowLayout {
            spacing: 8
            AppButton { visible: (row.value ?? []).length > 0; kind: "flat"; text: App.tr("Clear"); onClicked: row.set([]) }
            AppButton { text: App.tr("Configure…"); onClicked: layoutSheet.open() }
            MonitorSheet { id: layoutSheet; form: row.form; variants: !!row.spec.variants; onSaved: list => row.set(list) }
        }
    }
    Component { id: themes; ThemeChoices { options: row.spec.choices; value: row.value; onPicked: v => row.set(v) } }
    Component { id: publishers; Publishers { records: row.value ?? []; form: row.form } }
}
