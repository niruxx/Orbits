import QtQuick
import QtQuick.Layouts
import Orbits.Backend

// Stays at the bottom of pages whose changes are applied together.
Rectangle {
    id: bar
    property string status
    property bool dirty: false
    property bool busy: false
    property bool needsPassword: false
    property bool canApply: dirty
    property string applyLabel: App.tr("Apply")
    default property alias extra: extras.data
    signal applied
    signal reverted
    implicitHeight: row.implicitHeight + 24
    color: Theme.background
    bottomRightRadius: Theme.windowRadius
    Rectangle { width: parent.width; height: 1; color: Theme.divider }
    RowLayout {
        id: row
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: 12; bottomMargin: 12 }
        spacing: 10
        Icon { name: bar.dirty ? "edit" : "check"; size: 18; color: bar.dirty ? Theme.accentText : Theme.muted }
        Txt { Layout.fillWidth: true; text: bar.status; muted: true; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
        RowLayout { id: extras; spacing: 8 }
        AppButton { text: App.tr("Revert"); kind: "flat"; enabled: bar.dirty && !bar.busy; onClicked: bar.reverted() }
        AppButton { text: bar.applyLabel; kind: "primary"; symbol: bar.needsPassword ? "shield" : ""; busy: bar.busy; enabled: bar.canApply && !bar.busy; onClicked: bar.applied() }
    }
}
