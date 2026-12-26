import QtQuick
import QtQuick.Layouts

Rectangle {
    id: banner
    property string text
    property string action
    property bool warning: false
    property string icon: warning ? "warning" : "info"
    signal triggered
    implicitHeight: row.implicitHeight + 20
    radius: Theme.radius
    color: Theme.mix(Theme.background, warning ? Theme.warning : Theme.accent, 0.10)
    RowLayout {
        id: row
        anchors { fill: parent; leftMargin: 14; rightMargin: 10; topMargin: 10; bottomMargin: 10 }
        spacing: 12
        Icon { name: banner.icon; size: 18; color: banner.warning ? Theme.warning : Theme.accentText }
        Txt { Layout.fillWidth: true; text: banner.text; wrapMode: Text.Wrap }
        AppButton { visible: banner.action !== ""; text: banner.action; implicitHeight: 30; onClicked: banner.triggered() }
    }
}
