import QtQuick
import QtQuick.Templates as T

T.TextField {
    id: control
    property bool invalid: false
    property string name  // for screen readers, when there is no placeholder that says it
    implicitWidth: 240
    implicitHeight: Theme.control
    leftPadding: 12
    rightPadding: 12
    color: Theme.text
    font.pixelSize: Theme.body
    selectionColor: Theme.accent
    selectedTextColor: Theme.accentInk
    selectByMouse: true
    verticalAlignment: TextInput.AlignVCenter
    opacity: enabled ? 1 : 0.5
    Accessible.name: name || placeholderText
    background: Rectangle {
        radius: Theme.radius
        color: Theme.field
        border { width: control.activeFocus ? 2 : 1; color: control.invalid ? Theme.danger : control.activeFocus ? Theme.accent : Theme.border }
    }
    Txt {
        anchors { fill: parent; leftMargin: 12; rightMargin: 12 }
        verticalAlignment: Text.AlignVCenter
        text: control.placeholderText
        color: Theme.faint
        visible: !control.text && !control.preeditText
    }
}
