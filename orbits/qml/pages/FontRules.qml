import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    property var rules: ({emoji: "", hinting: [], substitutions: []})
    title: App.tr("Font Preferences")
    subtitle: App.tr("Per-user fontconfig preferences. Restart running apps after changes.")
    preferredWidth: 680
    onAboutToShow: { rules = App.fontsPage.rules(); emoji.text = rules.emoji }
    function put(name, list) { rules = Object.assign({}, rules, {[name]: list}) }
    function add(name, family, value) { if (family.trim() && value.trim()) put(name, rules[name].filter(r => r.family !== family.trim()).concat([{family: family.trim(), value: value.trim()}])) }
    Section { Layout.fillWidth: true; title: App.tr("Emoji Fallback"); SettingRow { first: true; label: App.tr("Emoji family"); subtitle: App.tr("Blank for the system default"); TextBox { id: emoji; name: App.tr("Emoji family") } } }
    Section {
        Layout.fillWidth: true
        title: App.tr("Per-Family Hinting")
        Repeater { model: sheet.rules.hinting; SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.family; subtitle: modelData.value; IconButton { symbol: "trash"; text: App.tr("Remove Font Rule"); onClicked: sheet.put("hinting", sheet.rules.hinting.filter((r, i) => i !== index)) } } }
        SettingRow { first: !sheet.rules.hinting.length; label: App.tr("Add rule"); TextBox { id: hintFamily; implicitWidth: 170; placeholderText: App.tr("Font family") } DropDown { id: hint; implicitWidth: 120; name: App.tr("Hinting"); options: [{value: "none", label: App.tr("None")}, {value: "slight", label: App.tr("Slight")}, {value: "medium", label: App.tr("Medium")}, {value: "full", label: App.tr("Full")}]; value: "slight"; onPicked: v => value = v } IconButton { symbol: "plus"; text: App.tr("Add Hinting Rule"); onClicked: { sheet.add("hinting", hintFamily.text, hint.value); hintFamily.text = "" } } }
    }
    Section {
        Layout.fillWidth: true
        title: App.tr("Font Substitutions")
        Repeater { model: sheet.rules.substitutions; SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.family; subtitle: "→ " + modelData.value; IconButton { symbol: "trash"; text: App.tr("Remove Font Rule"); onClicked: sheet.put("substitutions", sheet.rules.substitutions.filter((r, i) => i !== index)) } } }
        SettingRow { first: !sheet.rules.substitutions.length; label: App.tr("Add rule"); TextBox { id: from; implicitWidth: 150; placeholderText: App.tr("Requested") } TextBox { id: to; implicitWidth: 150; placeholderText: App.tr("Replacement") } IconButton { symbol: "plus"; text: App.tr("Add Substitution"); onClicked: { sheet.add("substitutions", from.text, to.text); from.text = to.text = "" } } }
    }
    footer: [Item { Layout.fillWidth: true }, AppButton { kind: "primary"; text: App.tr("Save"); onClicked: if (App.fontsPage.saveRules(Object.assign({}, sheet.rules, {emoji: emoji.text}))) sheet.close() }]
}
