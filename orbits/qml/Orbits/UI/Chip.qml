import QtQuick
import QtQuick.Templates as T

T.Button {
    id: control
    property string symbol
    implicitHeight: 32
    implicitWidth: row.implicitWidth + 28
    Accessible.role: Accessible.RadioButton
    Accessible.name: text
    Accessible.checked: checked
    readonly property color foreground: checked ? Theme.accentInk : Theme.text
    Keys.onReturnPressed: click()
    contentItem: Item {
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 7
            Icon { visible: control.symbol !== ""; anchors.verticalCenter: parent.verticalCenter; name: control.symbol; size: 16; color: control.foreground }
            Txt { anchors.verticalCenter: parent.verticalCenter; text: control.text; color: control.foreground; font.pixelSize: 13; font.weight: control.checked ? Font.DemiBold : Font.Medium }
        }
    }
    background: Rectangle {
        radius: height / 2
        color: control.checked ? Theme.accent : control.down ? Theme.pressed : control.hovered ? Theme.hover : Theme.field
        border { width: control.checked ? 0 : 1; color: Theme.border }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        FocusRing { target: control; radius: 19 }
    }
}
