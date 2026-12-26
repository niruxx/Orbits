import QtQuick
import QtQuick.Templates as T

T.Slider {
    id: control
    property string name
    implicitWidth: 200
    implicitHeight: 24
    padding: 8
    wheelEnabled: false
    Accessible.name: name
    background: Rectangle {
        x: control.leftPadding
        y: (control.height - height) / 2
        width: control.availableWidth
        height: 4
        radius: 2
        color: Theme.pressed
        Rectangle { width: control.visualPosition * parent.width; height: parent.height; radius: 2; color: Theme.accent }
    }
    handle: Rectangle {
        x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
        y: (control.height - height) / 2
        width: 16; height: 16; radius: 8
        color: Theme.dark ? Theme.text : "#ffffff"
        border { width: Theme.dark ? 0 : 1; color: Theme.faint }
        FocusRing { target: control; radius: 11 }
    }
}
