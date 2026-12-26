import QtQuick

Rectangle {
    property string symbol
    property bool hot
    property bool held
    y: 1
    width: 32
    height: parent ? parent.height - 2 : 0
    radius: Theme.radius - 1
    color: held ? Theme.pressed : hot ? Theme.hover : Theme.clear(Theme.hover)
    opacity: enabled ? 1 : 0.35
    Icon { anchors.centerIn: parent; name: parent.symbol; size: 14; color: Theme.muted }
}
