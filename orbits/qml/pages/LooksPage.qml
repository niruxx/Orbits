import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var looks: App.looksPage
    function shown() {}
    component LookCard: Rectangle {
        id: card
        property string key
        property string title
        property string subtitle
        property string image
        property var dots: []
        implicitHeight: 236
        radius: Theme.radiusLarge
        color: Theme.surface
        border { width: 1; color: Theme.dark ? "transparent" : Theme.divider }
        Item { x: 1; y: 1; width: parent.width - 2; height: 168; clip: true
            Thumb { anchors.fill: parent; source: card.image; rounded: false; fallback: "looks" }
            Corners { anchors.fill: parent; below: false; radius: Theme.radiusLarge - 1 }
            Row { anchors { right: parent.right; bottom: parent.bottom; margins: 10 } spacing: 5; Repeater { model: card.dots; Rectangle { required property string modelData; width: 18; height: 18; radius: 9; color: modelData; border { width: 1; color: "#60ffffff" } } } }
        }
        RowLayout {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 12; leftMargin: 16 }
            spacing: 8
            ColumnLayout { Layout.fillWidth: true; spacing: 1; Txt { Layout.fillWidth: true; text: card.title; font.weight: Font.DemiBold } Txt { Layout.fillWidth: true; text: card.subtitle; muted: true; font.pixelSize: 13 } }
            MenuButton {
                text: App.tr("Look Actions")
                entries: [{id: "update", label: App.tr("Update to Current Desktop"), icon: "refresh"}, {id: "rename", label: App.tr("Rename…"), icon: "edit"}, {id: "export", label: App.tr("Export…"), icon: "save"}, {id: "share", label: App.tr("Share Gallery Bundle…"), icon: "share"}, {id: "delete", label: App.tr("Delete"), icon: "trash", danger: true}]
                onPicked: id => { const l = page.looks, k = card.key; if (id === "update") save.show(k); else if (id === "rename") { rename.key = k; newName.text = l.nameOf(k); rename.open() } else if (id === "export") Pick.save(App.tr("Export Look"), l.exportName(k), "orbits", u => l.exportLook(k, u)); else if (id === "share") Pick.folder(App.tr("Export Community Gallery Bundle"), f => l.share(k, f)); else l.remove(k) }
            }
            AppButton { kind: "primary"; implicitHeight: 32; text: App.tr("Apply"); onClicked: page.looks.applyRequested(card.key) }
        }
    }
    PageScroll {
        id: scroll
        anchors.fill: parent
        maximum: 1400
        PageHeader {
            Layout.fillWidth: true
            Layout.topMargin: Theme.pageTop
            title: App.tr("Looks")
            subtitle: App.tr("Whole-desktop setups you can switch between")
            AppButton { symbol: "globe"; text: App.tr("Community"); onClicked: gallery.open() }
            AppButton { symbol: "clock"; text: App.tr("Schedule"); onClicked: schedule.open() }
            AppButton { symbol: "import"; text: App.tr("Import"); onClicked: Pick.file(App.tr("Import Look"), [App.tr("Orbits Looks") + " (*.orbits)"], u => page.looks.importFile(u)) }
            AppButton { kind: "primary"; symbol: "save"; text: App.tr("Save Current Look"); onClicked: save.show("") }
        }
        EmptyState { Layout.fillWidth: true; Layout.topMargin: 40; visible: saved.count === 0; icon: "looks"; title: App.tr("No Looks Yet"); text: App.tr("Save your current wallpaper, themes, fonts and colors as a Look, then switch between setups — or share them as a file."); action: App.tr("Save Current Look"); onTriggered: save.show("") }
        Flow {
            id: flow
            Layout.fillWidth: true
            visible: saved.count > 0
            spacing: 18
            readonly property int columns: Math.max(1, Math.floor((width + 18) / 318))
            Repeater { id: saved; model: page.looks.rows; LookCard { required key; required title; required subtitle; required image; required dots; width: Math.floor((flow.width - (flow.columns - 1) * 18) / flow.columns) } }
        }
        Section {
            Layout.fillWidth: true
            visible: history.count > 0
            title: App.tr("History")
            subtitle: App.tr("Saved automatically before each Look is applied")
            Repeater { id: history; model: page.looks.historyRows; SettingRow { required property string key; required property string title; required property int index; required subtitle; first: index === 0; symbol: "clock"; label: title; IconButton { symbol: "star"; text: App.tr("Keep as a Look"); onClicked: page.looks.keep(key) } AppButton { text: App.tr("Restore"); onClicked: page.looks.applyRequested(key) } } }
        }
    }
    Sheet {
        id: save
        property string key
        function show(k) { key = k; const d = page.looks.saveDefaults(k); name.text = d.name; login.checked = d.login; shot.checked = false; open(); name.forceActiveFocus() }
        Connections { target: page.looks; function onSaved() { save.close(); schedule.close() } }
        title: key ? App.tr("Update Look") : App.tr("Save Current Look")
        subtitle: App.tr("Captures your wallpaper, themes, fonts, accent color and app colors.")
        preferredWidth: 520
        Section {
            Layout.fillWidth: true
            SettingRow { first: true; label: App.tr("Name"); TextBox { id: name; name: App.tr("Name"); implicitWidth: 280 } }
            SettingRow { label: App.tr("Include login screen"); subtitle: App.tr("GDM settings only"); Toggle { id: login; name: App.tr("Include login screen") } }
            SettingRow { label: App.tr("Capture desktop screenshot"); subtitle: App.tr("Uses the desktop screenshot portal; included when this Look is exported"); Toggle { id: shot; name: App.tr("Capture desktop screenshot") } }
        }
        footer: [Item { Layout.fillWidth: true }, AppButton { kind: "primary"; text: App.tr("Save"); onClicked: page.looks.save(save.key, name.text, login.checked, shot.checked) }]
    }
    Sheet {
        id: rename
        property string key
        title: App.tr("Rename Look")
        preferredWidth: 420
        TextBox { id: newName; Layout.fillWidth: true; Accessible.name: App.tr("Name"); onAccepted: renameButton.click() }
        footer: [Item { Layout.fillWidth: true }, AppButton { id: renameButton; kind: "primary"; text: App.tr("Rename"); enabled: newName.text.trim() !== ""; onClicked: { page.looks.rename(rename.key, newName.text); rename.close() } }]
    }
    LookSchedule { id: schedule }
    LookGallery { id: gallery }
}
