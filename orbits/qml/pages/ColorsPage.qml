import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var colors: App.colorsPage
    function shown() { colors.changed() }
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        PageScroll {
            Layout.fillWidth: true
            Layout.fillHeight: true
            maximum: 1040
            PageHeader {
                Layout.fillWidth: true
                Layout.topMargin: Theme.pageTop
                title: App.tr("App Colors")
                subtitle: App.tr("One palette for GTK, Plasma and Qt apps, each applied on its own")
                Segmented { name: App.tr("Style"); options: [{value: "light", label: App.tr("Light")}, {value: "dark", label: App.tr("Dark")}]; value: page.colors.variant; onPicked: v => page.colors.setVariant(v) }
            }
            ColorPreview { Layout.fillWidth: true; palette_: page.colors.palette; applied: page.colors.applied && !page.colors.dirty }
            Section {
                Layout.fillWidth: true
                title: App.tr("Presets")
                titleActions: [
                    AppButton { text: App.tr("From Wallpaper"); symbol: "wand"; busy: page.colors.busy; enabled: !busy; onClicked: page.colors.fromCurrentWallpaper() },
                    AppButton { text: App.tr("From Image…"); enabled: !page.colors.busy; onClicked: Pick.image(App.tr("Choose Wallpaper for Colors"), u => page.colors.fromImage(u)) },
                    MenuButton { text: App.tr("Palette Actions"); entries: [{id: "import", label: App.tr("Import Palette…"), icon: "import"}, {id: "save", label: App.tr("Save Palette to Gallery…"), icon: "save"}, {id: "web", label: App.tr("Browse Gradience Presets"), icon: "external"}]; onPicked: id => { if (id === "import") Pick.file(App.tr("Import Palette"), [App.tr("Palette JSON") + " (*.json)"], u => page.colors.importPalette(u)); else if (id === "save") { paletteName.text = page.colors.preset; savePalette.open() } else App.openUrl("https://github.com/GradienceTeam/Community") } }]
                Flow {
                    Layout.fillWidth: true
                    Layout.margins: 12
                    spacing: 8
                    Repeater {
                        model: page.colors.presets
                        T.Button {
                            id: preset
                            required property var modelData
                            readonly property bool current: page.colors.preset === modelData.name
                            implicitWidth: 132
                            implicitHeight: 66
                            Accessible.role: Accessible.RadioButton
                            Accessible.name: modelData.name
                            Accessible.checked: current
                            onClicked: page.colors.choosePreset(modelData.name)
                            Keys.onReturnPressed: click()
                            contentItem: Item {
                                Row { x: 12; y: 12; Repeater { model: preset.modelData.dots; Rectangle { required property string modelData; width: 20; height: 20; radius: 10; color: modelData; border { width: 1; color: Theme.border } } } }
                                Txt { x: 12; y: 39; width: 108; text: preset.modelData.name; font { pixelSize: 13; weight: preset.current ? Font.DemiBold : Font.Medium } }
                            }
                            background: Rectangle { radius: Theme.radius; color: preset.hovered ? Theme.hover : Theme.clear(Theme.hover); border { width: preset.current ? 2 : 1; color: preset.current ? Theme.accent : Theme.border } FocusRing { target: preset } }
                        }
                    }
                }
            }
            Section {
                Layout.fillWidth: true
                title: App.tr("Colors")
                subtitle: App.tr("{style} style · preset: {name}").replace("{style}", page.colors.variant === "dark" ? App.tr("Dark") : App.tr("Light")).replace("{name}", page.colors.preset)
                SettingRow { first: true; label: App.tr("Customize this style"); subtitle: App.tr("Off keeps each toolkit's default colors for this style"); Toggle { name: App.tr("Customize this style"); checked: page.colors.customized; onToggled: { const v = checked; checked = Qt.binding(() => page.colors.customized); page.colors.setCustomized(v) } } }
                GridLayout {
                    Layout.fillWidth: true
                    columns: width > 700 ? 2 : 1
                    columnSpacing: 0
                    rowSpacing: 0
                    Repeater { model: page.colors.roles; SettingRow { required property var modelData; Layout.preferredWidth: 1; enabled: page.colors.customized; label: modelData.label; ColorButton { name: modelData.label; value: page.colors.palette[modelData.id] ?? ""; onPicked: c => page.colors.setColor(modelData.id, c) } } }
                }
            }
            Section {
                Layout.fillWidth: true
                title: App.tr("Apply To")
                Repeater {
                    model: page.colors.targets
                    SettingRow { required property var modelData; required property int index; first: index === 0; enabled: !modelData.parent || page.colors.targets.some(t => t.id === modelData.parent && t.checked); opacity: enabled ? 1 : 0.5; label: modelData.label + (modelData.applied ? " · " + App.tr("applied") : ""); subtitle: modelData.detail; Toggle { name: modelData.label; checked: modelData.checked; onToggled: { const v = checked; checked = Qt.binding(() => modelData.checked); page.colors.setTarget(modelData.id, v) } } }
                }
                SettingRow { label: App.tr("Match login screen colors"); subtitle: App.tr("Open the login editor with this accent; press Apply there to save"); AppButton { text: App.tr("Open Editor"); onClicked: page.colors.matchLogin() } }
            }
            Section {
                id: exports
                property var chosen: page.colors.exports.filter(e => e.checked).map(e => e.id)
                Layout.fillWidth: true
                title: App.tr("Export Colors")
                subtitle: App.tr("Create importable color files for your selected style. Existing application settings are kept.")
                titleActions: AppButton { text: App.tr("Export…"); symbol: "save"; enabled: exports.chosen.length > 0; onClicked: Pick.folder(App.tr("Export Palette Colors"), f => page.colors.exportTo(exports.chosen, f)) }
                Flow { Layout.fillWidth: true; Layout.margins: 14; spacing: 22; Repeater { model: page.colors.exports; CheckItem { required property var modelData; text: modelData.label; checked: exports.chosen.includes(modelData.id); onToggled: exports.chosen = checked ? exports.chosen.concat([modelData.id]) : exports.chosen.filter(i => i !== modelData.id) } } }
            }
        }
        ApplyBar { Layout.fillWidth: true; status: page.colors.status; dirty: page.colors.dirty; onApplied: page.colors.apply(); onReverted: page.colors.revertDraft(); AppButton { visible: page.colors.applied; kind: "flat"; text: App.tr("Remove Colors"); onClicked: page.colors.remove() } }
    }
    Sheet {
        id: savePalette
        title: App.tr("Save Palette")
        preferredWidth: 420
        TextBox { id: paletteName; Layout.fillWidth: true; placeholderText: App.tr("Palette name"); onAccepted: savePaletteButton.click() }
        footer: [Item { Layout.fillWidth: true }, AppButton { id: savePaletteButton; kind: "primary"; text: App.tr("Save"); onClicked: { page.colors.savePalette(paletteName.text); savePalette.close() } }]
    }
}
