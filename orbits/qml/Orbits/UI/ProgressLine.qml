import QtQuick

Rectangle {
    id: line
    property real value: 0
    implicitHeight: 4
    implicitWidth: 120
    radius: 2
    color: Theme.pressed
    clip: true
    Accessible.role: Accessible.ProgressBar
    Accessible.name: Math.round(value * 100) + "%"
    Rectangle { height: parent.height; radius: 2; color: Theme.accent; width: Math.max(0.04, Math.min(1, line.value)) * parent.width; Behavior on width { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
}
