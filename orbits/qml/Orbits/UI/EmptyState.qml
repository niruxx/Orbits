import QtQuick
import Orbits.Backend

// Loading, empty and error states share one layout.
Item {
    id: state
    property string icon: "info"
    property string title
    property string text
    property string action
    property bool busy: false
    signal triggered
    implicitHeight: column.implicitHeight + 40
    Column {
        id: column
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 440)
        spacing: 10
        Spinner { anchors.horizontalCenter: parent.horizontalCenter; visible: state.busy; size: 32 }
        Icon { anchors.horizontalCenter: parent.horizontalCenter; visible: !state.busy; name: state.icon; size: 40; color: Theme.faint }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: state.title; visible: text !== ""; font { pixelSize: 17; weight: Font.DemiBold } wrapMode: Text.Wrap }
        Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: state.text; visible: text !== ""; muted: true; wrapMode: Text.Wrap; lineHeight: 1.2 }
        Item { width: 1; height: 4; visible: state.action !== "" }
        AppButton { anchors.horizontalCenter: parent.horizontalCenter; visible: state.action !== ""; text: state.action; onClicked: state.triggered() }
    }
}
