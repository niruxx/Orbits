import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    property string tab: "background"
    readonly property var login: App.loginPage
    readonly property var tabs: login.tabs
    function shown() { login.shown() }
    Connections { target: page.login; function onTabRequested(tab) { page.tab = tab } }
    EmptyState { anchors.fill: parent; visible: !page.login.manager; icon: "user"; title: App.tr("No Supported Login Manager"); text: page.login.activeName ? App.tr("This system starts {name}. Orbits can customize GDM, SDDM and Plasma Login Manager.").replace("{name}", page.login.activeName) : App.tr("Orbits can customize GDM, SDDM and Plasma Login Manager.") }
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        visible: !!page.login.manager
        PageScroll {
            Layout.fillWidth: true
            Layout.fillHeight: true
            maximum: 1000
            spacing: 20
            PageHeader {
                Layout.fillWidth: true
                Layout.topMargin: Theme.pageTop
                title: App.tr("Login Screen")
                subtitle: App.tr("Customize {name}").replace("{name}", page.login.managerName)
                DropDown { visible: page.login.managers.length > 1; name: App.tr("Login Manager"); options: page.login.managers.map(m => ({value: m.id, label: m.title + (m.active ? " · " + App.tr("active") : "")})); value: page.login.manager; implicitWidth: 250; onPicked: v => page.login.selectManager(v) }
                AppButton { symbol: "eye"; text: App.tr("Preview Greeter"); enabled: !page.login.busy && !page.login.previewing; onClicked: page.login.previewGreeter(); Accessible.description: App.tr("Opens the real login screen in a window") }
                MenuButton { text: App.tr("More"); entries: [{id: "reset", label: App.tr("Reset to Defaults…"), icon: "undo", danger: true}, {id: "folder", label: page.login.manager === "gdm" ? App.tr("Open Theme Backup Folder") : App.tr("Open Configuration Folder"), icon: "folder"}]; onPicked: id => id === "reset" ? page.login.reset() : page.login.openBackup() }
            }
            Repeater { model: page.login.notices; Banner { required property var modelData; Layout.fillWidth: true; warning: true; text: modelData.text; action: modelData.action; onTriggered: page.login.notice(modelData.id) } }
            Segmented { Layout.alignment: Qt.AlignHCenter; visible: page.login.manager === "gdm"; name: App.tr("Preview"); options: [{value: "login", label: App.tr("Login Screen")}, {value: "lock", label: App.tr("Lock Screen")}]; value: preview.mode; onPicked: v => preview.mode = v }
            LoginPreview { id: preview; Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: Math.min(780, parent.width); login: page.login }
            Txt { Layout.alignment: Qt.AlignHCenter; Layout.topMargin: -10; muted: true; font.pixelSize: 12; text: page.login.manager === "sddm" ? App.tr("A sketch. Preview Greeter shows the selected theme itself.") : page.login.manager === "plasmalogin" ? App.tr("A sketch of your settings. Preview Greeter shows the real login screen without its background, which Plasma draws separately.") : App.tr("A sketch of your settings. Preview Greeter shows the real login screen.") }
            Segmented { Layout.alignment: Qt.AlignHCenter; name: App.tr("Settings"); options: page.tabs.map(t => ({value: t.id, label: t.title})); value: page.tab; onPicked: v => page.tab = v }
            FormView { Layout.fillWidth: true; form: page.login; sections: (page.tabs.find(t => t.id === page.tab) ?? {sections: []}).sections }
        }
        ApplyBar { Layout.fillWidth: true; needsPassword: true; dirty: page.login.dirty; busy: page.login.busy; status: page.login.dirty ? App.tr("Unsaved changes — applying requires your password") : App.tr("Originals are backed up and can be restored at any time"); onApplied: page.login.apply(); onReverted: page.login.revert() }
    }
    Sheet {
        preferredWidth: 440
        title: App.tr("Greeter Preview")
        visible: page.login.previewing
        closePolicy: Sheet.NoAutoClose
        onClosed: page.login.stopPreview()
        Txt { Layout.fillWidth: true; wrapMode: Text.Wrap; muted: true; lineHeight: 1.25; text: App.tr("The greeter is running in a separate window using your draft settings. Authentication is unavailable in this preview. Close it here when finished.") }
        footer: [Item { Layout.fillWidth: true }, AppButton { kind: "primary"; text: App.tr("Close Preview"); onClicked: page.login.stopPreview() }]
    }
}
