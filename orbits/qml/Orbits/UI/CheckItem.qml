import QtQuick
import QtQuick.Templates as T

T.CheckBox {
    id: control
    implicitWidth: contentItem.implicitWidth + leftPadding
    implicitHeight: Math.max(28, contentItem.implicitHeight)
    leftPadding: text ? 30 : 20
    opacity: enabled ? 1 : 0.45
    Accessible.name: text
    indicator: Rectangle {
        width: 20; height: 20; radius: 5
        anchors.verticalCenter: parent.verticalCenter
        color: control.checked ? Theme.accent : control.hovered ? Theme.hover : Theme.clear(Theme.hover)
        border { width: control.checked ? 0 : 1.5; color: Theme.faint }
        Icon { anchors.centerIn: parent; name: "check"; size: 15; color: Theme.accentInk; visible: control.checked }
        FocusRing { target: control; radius: 8 }
    }
    contentItem: Txt { text: control.text; verticalAlignment: Text.AlignVCenter }
}
