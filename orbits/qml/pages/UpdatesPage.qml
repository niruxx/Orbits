import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var transfers: App.transfers
    function shown() { transfers.shown() }
    function refresh() { transfers.check() }
    ColumnLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: Theme.pageTop }
        spacing: 16
        PageHeader {
            Layout.fillWidth: true
            title: App.tr("Updates")
            subtitle: page.transfers.lastChecked
            AppButton { text: App.tr("Check Now"); symbol: "refresh"; busy: page.transfers.checking; enabled: !busy; onClicked: page.transfers.check() }
            AppButton { kind: "primary"; text: App.tr("Update All"); enabled: page.transfers.updateCount > 0; onClicked: page.transfers.updateAll() }
        }
        Section { Layout.fillWidth: true; SettingRow { first: true; label: App.tr("Check automatically"); subtitle: App.tr("Looks for newer versions of installed items once a day"); Toggle { name: App.tr("Check automatically"); checked: page.transfers.automatic; onToggled: page.transfers.setAutomatic(checked) } } }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 8
            boundsBehavior: Flickable.StopAtBounds
            model: page.transfers.updateRows
            T.ScrollBar.vertical: Bar {}
            SmoothWheel { view: list }
            EmptyState { anchors.fill: parent; visible: list.count === 0; busy: page.transfers.checking; icon: "check"; title: busy ? App.tr("Checking for Updates…") : App.tr("Everything Is Up to Date") }
            delegate: Rectangle {
                id: row
                required property string key
                required property string title
                required property string detail
                required property string image
                required property bool busy
                width: list.width - 12
                height: 76
                radius: Theme.radiusLarge
                color: Theme.surface
                border { width: Theme.dark ? 0 : 1; color: Theme.divider }
                RowLayout {
                    anchors { fill: parent; margins: 12 }
                    spacing: 14
                    Thumb { implicitWidth: 80; implicitHeight: 52; radius: 6; decode: 320; source: row.image; behind: Theme.surface; fallback: "updates" }
                    ColumnLayout { Layout.fillWidth: true; spacing: 2; Txt { Layout.fillWidth: true; text: row.title; font.weight: Font.DemiBold } Txt { Layout.fillWidth: true; text: row.detail; muted: true; font.pixelSize: 13 } }
                    AppButton { text: App.tr("Update"); busy: row.busy; enabled: !busy; onClicked: page.transfers.update(row.key) }
                }
            }
        }
    }
}
