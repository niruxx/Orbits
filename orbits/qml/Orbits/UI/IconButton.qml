import QtQuick
import QtQuick.Templates as T

T.Button {
    id: control
    property string symbol
    property bool outlined: false
    property color tint: checked ? Theme.accentText : Theme.text
    property int symbolSize: Theme.icon
    implicitWidth: Theme.control
    implicitHeight: Theme.control
    opacity: enabled ? 1 : 0.4
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    contentItem: Item { Icon { anchors.centerIn: parent; name: control.symbol; color: control.tint; size: control.symbolSize } }
    background: Rectangle {
        radius: Theme.radius
        color: control.down ? Theme.pressed : control.hovered || control.checked ? Theme.hover : control.outlined ? Theme.field : Theme.clear(Theme.hover)
        border { width: control.outlined ? 1 : 0; color: Theme.border }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        FocusRing { target: control }
    }
    Tip { text: control.text; shown: control.hovered || control.visualFocus }
}
