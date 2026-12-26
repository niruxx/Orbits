import QtQuick
import Orbits.UI

// Orbits around the logo. The planets travel along them as you move through the pages.
Item {
    id: art
    property point center
    property real progress: 0  // position of the open page in the navigation, 0 to 1
    clip: true
    Behavior on progress { NumberAnimation { duration: Theme.slow * 2; easing.type: Easing.OutCubic } }
    Repeater {
        model: [{r: 34, a: 0.34}, {r: 66, a: 0.28}, {r: 104, a: 0.24}, {r: 146, a: 0.18}, {r: 192, a: 0.13}]
        Rectangle {
            required property var modelData
            x: art.center.x - modelData.r
            y: art.center.y - modelData.r
            width: modelData.r * 2
            height: width
            radius: modelData.r
            color: "transparent"
            border { width: 1; color: Theme.mix(Theme.sidebar, Theme.accent, modelData.a) }
        }
    }
    Repeater {
        model: [{r: 104, size: 9, from: -12, to: 12, fill: 0.85}, {r: 146, size: 6, from: 8, to: -8, fill: 0.55}]
        Item {
            required property var modelData
            x: art.center.x
            y: art.center.y
            rotation: modelData.from + (modelData.to - modelData.from) * art.progress
            transformOrigin: Item.TopLeft
            Rectangle { x: parent.modelData.r - width / 2 - 0.5; y: -height / 2; width: parent.modelData.size; height: width; radius: width / 2; color: Theme.mix(Theme.sidebar, Theme.accent, parent.modelData.fill) }
        }
    }
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 30
        gradient: Gradient { GradientStop { position: 0; color: Theme.clear(Theme.sidebar) } GradientStop { position: 1; color: Theme.sidebar } }
    }
}
