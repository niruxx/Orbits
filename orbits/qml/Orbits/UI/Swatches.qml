import QtQuick
import QtQuick.Templates as T

// options: [{value, label, color}]
Row {
    id: row
    property var options: []
    property var value
    signal picked(var value)
    spacing: 7
    Repeater {
        model: row.options
        T.Button {
            id: dot
            required property var modelData
            readonly property bool current: modelData.value === row.value
            implicitWidth: 26
            implicitHeight: 26
            Accessible.role: Accessible.RadioButton
            Accessible.name: modelData.label
            Accessible.checked: current
            onClicked: row.picked(modelData.value)
            Keys.onReturnPressed: click()
            background: Rectangle {
                radius: 13
                color: "transparent"
                border { width: dot.current || dot.visualFocus ? 2 : 0; color: Theme.text }
                Rectangle { anchors { fill: parent; margins: 4 } radius: 9; color: dot.modelData.color }
            }
            Tip { text: dot.modelData.label; shown: dot.hovered }
        }
    }
}
