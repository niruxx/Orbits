import QtQuick
import QtQuick.Templates as T

// kind: normal, primary, danger or flat
T.Button {
    id: control
    property string kind: "normal"
    property string symbol
    property bool busy: false
    readonly property color foreground: kind === "primary" ? Theme.accentInk : kind === "danger" ? "#ffffff" : Theme.text

    implicitHeight: Theme.control
    implicitWidth: Math.max(Theme.control, row.implicitWidth + leftPadding + rightPadding)
    leftPadding: text ? 14 : 8
    rightPadding: leftPadding
    opacity: enabled ? 1 : 0.45
    focusPolicy: Qt.StrongFocus
    scale: down ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
    Behavior on opacity { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
    Accessible.name: text
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()

    contentItem: Item {
        implicitWidth: row.implicitWidth
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Icon {
                anchors.verticalCenter: parent.verticalCenter
                visible: control.symbol !== "" && !control.busy
                name: control.symbol
                size: 18
                color: control.foreground
            }
            Spinner { anchors.verticalCenter: parent.verticalCenter; size: 16; visible: control.busy; color: control.foreground }
            Txt {
                anchors.verticalCenter: parent.verticalCenter
                visible: text !== ""
                text: control.text
                color: control.foreground
                font.weight: control.kind === "primary" || control.kind === "danger" ? Font.DemiBold : Font.Medium
            }
        }
    }
    background: Rectangle {
        radius: Theme.radius
        color: control.kind === "primary" ? (control.down ? Qt.darker(Theme.accent, 1.15) : control.hovered ? Qt.lighter(Theme.accent, 1.06) : Theme.accent)
             : control.kind === "danger" ? (control.down ? Qt.darker(Theme.dangerFill, 1.15) : control.hovered ? Qt.lighter(Theme.dangerFill, 1.08) : Theme.dangerFill)
             : control.down ? Theme.pressed : control.hovered || control.checked ? Theme.hover : control.kind === "flat" ? Theme.clear(Theme.hover) : Theme.surface
        border { width: control.kind === "normal" ? 1 : 0; color: Theme.border }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        FocusRing { target: control }
    }
}
