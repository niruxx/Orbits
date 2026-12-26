import QtQuick

// Empty space that works like a title bar: drag to move, double-click to maximize, right-click for the window menu.
MouseArea {
    id: area
    readonly property var host: Window.window
    property point origin
    acceptedButtons: Qt.LeftButton | Qt.RightButton
    preventStealing: true
    onPressed: mouse => {
        origin = Qt.point(mouse.x, mouse.y)
        if (mouse.button === Qt.RightButton) host.showWindowMenu(area, mouse.x, mouse.y)
    }
    onPositionChanged: mouse => {
        if (mouse.buttons & Qt.LeftButton && Math.hypot(mouse.x - origin.x, mouse.y - origin.y) > Qt.styleHints.startDragDistance) host.startSystemMove()
    }
    onDoubleClicked: mouse => { if (mouse.button === Qt.LeftButton) host.toggleMaximized() }
}
