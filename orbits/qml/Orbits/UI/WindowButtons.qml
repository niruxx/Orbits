import QtQuick
import QtQuick.Templates as T
import Orbits.Backend

// Minimize, maximize and close in the order the desktop uses.
Row {
    id: bar
    property var names: []
    property bool maximized: false
    property bool active: true
    signal minimize
    signal toggleMaximized
    signal close
    spacing: 2
    visible: names.length > 0
    opacity: active ? 1 : 0.55
    Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
    Repeater {
        model: bar.names
        T.Button {
            id: button
            required property string modelData
            readonly property bool closes: modelData === "close"
            implicitWidth: 32
            implicitHeight: 32
            focusPolicy: Qt.NoFocus
            text: closes ? App.tr("Close") : modelData === "minimize" ? App.tr("Minimize") : bar.maximized ? App.tr("Restore") : App.tr("Maximize")
            Accessible.name: text
            onClicked: closes ? bar.close() : modelData === "minimize" ? bar.minimize() : bar.toggleMaximized()
            contentItem: Item { Icon { anchors.centerIn: parent; size: 20; name: button.closes ? "close" : button.modelData === "minimize" ? "win-min" : bar.maximized ? "win-restore" : "win-max"; color: button.closes && button.hovered ? "#ffffff" : Theme.text } }
            background: Rectangle {
                radius: Theme.radius
                color: button.closes && button.hovered ? (button.down ? Qt.darker(Theme.dangerFill, 1.15) : Theme.dangerFill) : button.down ? Theme.pressed : button.hovered ? Theme.hover : Theme.clear(Theme.hover)
                Behavior on color { ColorAnimation { duration: Theme.fast } }
            }
        }
    }
}
