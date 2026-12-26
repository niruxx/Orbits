import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var transfers: App.transfers
    function shown() {}
    ColumnLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: Theme.pageTop }
        spacing: 16
        PageHeader {
            Layout.fillWidth: true
            title: App.tr("Downloads")
            subtitle: page.transfers.active ? App.tr("{n} in progress").replace("{n}", page.transfers.active) : App.tr("Installation progress and history")
            AppButton { text: App.tr("Clear Finished"); enabled: list.count > page.transfers.active; onClicked: page.transfers.clearFinished() }
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 8
            boundsBehavior: Flickable.StopAtBounds
            model: page.transfers.downloadRows
            T.ScrollBar.vertical: Bar {}
            SmoothWheel { view: list }
            EmptyState { anchors.fill: parent; visible: list.count === 0; icon: "download"; title: App.tr("No Downloads Yet"); text: App.tr("Wallpapers, fonts and themes you install appear here with their progress.") }
            delegate: Rectangle {
                id: job
                required property string key
                required property string title
                required property string jobState
                required property string stateLabel
                required property string detail
                required property string error
                required property real progress
                readonly property bool running: jobState === "downloading" || jobState === "queued"
                width: list.width - 12
                implicitHeight: row.implicitHeight + 24
                radius: Theme.radiusLarge
                color: Theme.surface
                border { width: Theme.dark ? 0 : 1; color: Theme.divider }
                RowLayout {
                    id: row
                    anchors { fill: parent; leftMargin: 16; rightMargin: 12; topMargin: 12; bottomMargin: 12 }
                    spacing: 14
                    Icon { name: ({completed: "check", failed: "warning", cancelled: "close", paused: "pause"})[job.jobState] ?? "download"; color: job.jobState === "failed" ? Theme.danger : job.jobState === "completed" ? Theme.success : Theme.muted }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        Txt { Layout.fillWidth: true; text: job.title; font.weight: Font.DemiBold }
                        ProgressLine { visible: job.running || job.jobState === "paused"; Layout.fillWidth: true; value: job.progress }
                        Txt { Layout.fillWidth: true; text: job.stateLabel + " · " + job.detail; muted: true; font.pixelSize: 13 }
                        Txt { Layout.fillWidth: true; visible: text !== ""; text: job.error; color: Theme.danger; font.pixelSize: 13; wrapMode: Text.Wrap }
                    }
                    IconButton { visible: job.running || job.jobState === "paused"; symbol: job.jobState === "paused" ? "play" : "pause"; text: job.jobState === "paused" ? App.tr("Resume") : App.tr("Pause"); onClicked: page.transfers.toggle(job.key) }
                    IconButton { visible: job.running || job.jobState === "paused"; symbol: "close"; text: App.tr("Cancel"); onClicked: page.transfers.cancel(job.key) }
                }
            }
        }
    }
}
