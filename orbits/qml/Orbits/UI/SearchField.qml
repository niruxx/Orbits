import QtQuick
import QtQuick.Templates as T
import Orbits.Backend

T.TextField {
    id: control
    property int delay: 300
    signal searched(string text)
    implicitWidth: 340
    implicitHeight: Theme.control + 2
    leftPadding: 38
    rightPadding: text ? 36 : 12
    color: Theme.text
    font.pixelSize: Theme.body
    placeholderTextColor: Theme.faint
    selectionColor: Theme.accent
    selectedTextColor: Theme.accentInk
    selectByMouse: true
    verticalAlignment: TextInput.AlignVCenter
    Accessible.name: placeholderText
    onTextEdited: timer.restart()
    onAccepted: { timer.stop(); searched(text) }
    Keys.onEscapePressed: event => { if (text) clear2(); else event.accepted = false }
    function clear2() { text = ""; timer.stop(); searched("") }
    Timer { id: timer; interval: control.delay; onTriggered: control.searched(control.text) }
    background: Rectangle {
        radius: Theme.radius
        color: Theme.field
        border { width: control.activeFocus ? 2 : 1; color: control.activeFocus ? Theme.accent : Theme.border }
    }
    Txt {
        anchors { fill: parent; leftMargin: control.leftPadding; rightMargin: 12 }
        verticalAlignment: Text.AlignVCenter
        text: control.placeholderText
        color: Theme.faint
        visible: !control.text && !control.preeditText
    }
    Icon { x: 12; anchors.verticalCenter: parent.verticalCenter; name: "search"; size: 18; color: Theme.muted }
    IconButton {
        anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter }
        implicitWidth: 28; implicitHeight: 28; symbolSize: 14
        visible: control.text !== ""
        focusPolicy: Qt.NoFocus
        symbol: "close"
        text: App.tr("Clear")
        onClicked: control.clear2()
    }
}
