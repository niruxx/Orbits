import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var check: App.systemCheck
    function shown() { if (check.state === "idle") check.shown() }
    function refresh() { check.shown() }
    PageScroll {
        anchors.fill: parent
        maximum: 860
        PageHeader { Layout.fillWidth: true; Layout.topMargin: Theme.pageTop; title: App.tr("System Check"); subtitle: App.tr("Which Orbits features work on this system"); AppButton { text: App.tr("Check Again"); symbol: "refresh"; busy: page.check.state === "loading"; enabled: !busy; onClicked: page.check.shown() } }
        EmptyState { Layout.fillWidth: true; visible: page.check.state !== "ready"; busy: page.check.state !== "error"; icon: "warning"; title: busy ? App.tr("Checking…") : App.tr("Couldn't Check This System"); text: page.check.error }
        Banner { Layout.fillWidth: true; visible: page.check.state === "ready"; warning: page.check.problems > 0; icon: warning ? "warning" : "check"; text: page.check.problems ? App.tr("{n} things to look at. Some features are limited; details below.").replace("{n}", page.check.problems) : App.tr("All Orbits features are available on this system.") }
        Section {
            Layout.fillWidth: true
            visible: page.check.state === "ready" && (page.check.missing.length > 0 || page.check.installing)
            SettingRow {
                first: true; symbol: "download"; label: App.tr("Missing packages"); subtitle: page.check.missing.join(", ")
                AppButton { kind: "primary"; symbol: "download"; text: page.check.installing ? App.tr("Installing…") : App.tr("Install All"); busy: page.check.installing; enabled: !busy; onClicked: page.check.installMissing() }
            }
        }
        Repeater {
            model: page.check.groups
            Section { id: group; required property var modelData; Layout.fillWidth: true; title: modelData.title; Repeater { model: group.modelData.rows; SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.title; subtitle: modelData.detail; Icon { name: modelData.status === "ok" ? "check" : modelData.status === "info" ? "info" : "warning"; color: modelData.status === "ok" ? Theme.success : modelData.status === "info" ? Theme.muted : Theme.warning; Accessible.ignored: false; Accessible.name: modelData.status } } } }
        }
    }
}
