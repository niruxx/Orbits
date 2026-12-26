import QtQuick

Rectangle {
    color: Theme.popup
    radius: Theme.radius + 2
    border { width: 1; color: Theme.border }
    // A soft edge that also works without shader effects.
    Rectangle { z: -1; anchors { fill: parent; margins: -3; topMargin: -1; bottomMargin: -5 } radius: parent.radius + 3; color: "#000000"; opacity: 0.12 }
}
