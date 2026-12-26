import QtQuick

IconButton {
    id: control
    property var entries: []
    signal picked(string id)
    symbol: "more"
    Accessible.role: Accessible.ButtonMenu
    onClicked: menu.popup(control, control.width - menu.implicitWidth, control.height + 4)
    PopMenu { id: menu; entries: control.entries; onPicked: id => control.picked(id) }
}
