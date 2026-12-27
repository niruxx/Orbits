import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    readonly property var library: App.libraryPage
    property var info: ({})
    property int index: 0
    title: info.title ?? ""
    subtitle: info.meta ?? ""
    preferredWidth: 860
    function load() { info = library.entry(library.openKey); index = Math.min(index, Math.max(0, (info.files ?? []).length - 1)); if (!info.key) close() }
    onClosed: if (collections.text !== info.collections) library.saveCollections(info.key ?? "", collections.text)
    Connections { target: sheet.library; function onOpened() { sheet.index = 0; sheet.load(); collections.text = sheet.info.collections ?? ""; sheet.open() } function onChanged() { if (sheet.opened) sheet.load() } }
    Connections { target: App.tools; function onEditorChanged() { if (sheet.opened) sheet.close() } }
    EditorSheet {}
    headerActions: IconButton { symbol: sheet.info.favorite ? "star-filled" : "star"; tint: sheet.info.favorite ? Theme.accentText : Theme.text; text: sheet.info.favorite ? App.tr("Remove from Favorites") : App.tr("Add to Favorites"); onClicked: sheet.library.toggleFavorite(sheet.info.key) }
    Thumb { Layout.fillWidth: true; Layout.preferredHeight: Math.min(sheet.width * 0.5, 440); decode: 1600; fillMode: Image.PreserveAspectFit; source: sheet.info.files?.[sheet.index]?.image ?? "" }
    Flow {
        Layout.fillWidth: true
        visible: (sheet.info.files ?? []).length > 1
        spacing: 8
        Repeater {
            model: sheet.info.files ?? []
            Item {
                id: file
                required property var modelData
                required property int index
                width: 104; height: 68
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: modelData.name
                Keys.onReturnPressed: sheet.index = index
                Thumb { anchors.fill: parent; radius: 8; decode: 320; source: file.modelData.image }
                Rectangle { anchors.fill: parent; color: "transparent"; radius: 8; border { width: 2; color: sheet.index === file.index || file.activeFocus ? Theme.accent : "transparent" } }
                Icon { visible: file.modelData.dark; anchors { right: parent.right; bottom: parent.bottom; margins: 6 } name: "moon"; size: 14; color: "#ffffff" }
                TapHandler { onTapped: sheet.index = file.index }
            }
        }
    }
    Section {
        Layout.fillWidth: true
        SettingRow { first: true; label: App.tr("Collections"); subtitle: App.tr("Separate names with commas"); TextBox { id: collections; name: App.tr("Collections"); implicitWidth: 260; onAccepted: sheet.library.saveCollections(sheet.info.key, text) } }
    }
    footer: [
        MenuButton { text: App.tr("More Actions"); entries: [{id: "edit", label: App.tr("Edit…"), icon: "edit"}, {id: "colors", label: App.tr("Generate App Colors"), icon: "drop"}, {id: "files", label: App.tr("Show in Files"), icon: "folder"}].concat(sheet.info.url ? [{id: "web", label: App.tr("Open in Browser"), icon: "external"}] : []).concat([{id: "uninstall", label: App.tr("Uninstall"), icon: "trash", danger: true}])
            onPicked: id => { const k = sheet.info.key, i = sheet.index, l = sheet.library; if (id === "edit") App.tools.edit(k, i); else if (id === "files") l.showInFiles(k, i); else if (id === "web") App.openUrl(sheet.info.url); else if (id === "colors") { sheet.close(); l.useForColors(k, i) } else { sheet.close(); l.uninstall(k) } } },
        Item { Layout.fillWidth: true },
        AppButton { text: App.tr("Use for Login Screen"); onClicked: { sheet.close(); sheet.library.useForLogin(sheet.info.key, sheet.index) } },
        AppButton { visible: !!sheet.info.canLock; text: App.tr("Set as Lock Screen"); onClicked: sheet.library.setLockScreen(sheet.info.key, sheet.index) },
        AppButton { kind: "primary"; text: App.tr("Set as Wallpaper"); onClicked: sheet.library.apply(sheet.info.key, sheet.index) }
    ]
}
