import QtQuick

// Drawn around the parent when it has keyboard focus.
Rectangle {
    property Item target: parent
    property real inset: -3
    anchors.fill: parent
    anchors.margins: inset
    radius: Theme.radius - inset
    color: "transparent"
    border { width: 2; color: Theme.accent }
    visible: target.visualFocus !== undefined ? target.visualFocus : target.activeFocus
}
