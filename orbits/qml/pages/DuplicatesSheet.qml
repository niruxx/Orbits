import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    property var groups: []
    title: App.tr("Duplicate Wallpapers")
    subtitle: groups.length ? App.tr("These files have identical contents. Review them before removing any from the library.") : ""
    Connections { target: App.tools; function onDuplicatesFound(groups) { sheet.groups = groups; sheet.open() } }
    EmptyState { Layout.fillWidth: true; visible: !sheet.groups.length; icon: "check"; title: App.tr("No Duplicates Found") }
    Repeater {
        model: sheet.groups
        Section {
            id: group
            required property var modelData
            Layout.fillWidth: true
            Repeater { model: group.modelData; SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData.title; subtitle: modelData.path; leading: Thumb { implicitWidth: 72; implicitHeight: 44; radius: 6; decode: 256; behind: Theme.surface; source: "local:" + modelData.path } IconButton { symbol: "folder"; text: App.tr("Show in Files"); onClicked: App.openPath(modelData.path.replace(/\/[^/]*$/, "")) } } }
        }
    }
}
