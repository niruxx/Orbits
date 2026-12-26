import QtQuick
import QtQuick.Templates as T

T.Switch {
    id: control
    property string name
    implicitWidth: 42
    implicitHeight: 24
    opacity: enabled ? 1 : 0.45
    Accessible.name: name
    indicator: Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: control.checked ? Theme.accent : Theme.pressed
        border { width: control.checked ? 0 : 1; color: Theme.border }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Rectangle {
            width: 18; height: 18; radius: 9; y: 3
            x: control.checked ? parent.width - width - 3 : 3
            color: control.checked ? Theme.accentInk : Theme.muted
            Behavior on x { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
        }
        FocusRing { target: control; radius: 16 }
    }
}
