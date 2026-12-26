import QtQuick
import Orbits.Backend

AppButton {
    id: control
    property string value
    property string name
    property bool monospaced: false
    signal picked(string value)
    text: value || App.tr("Default")
    symbol: "font"
    implicitWidth: Math.min(280, Math.max(120, implicitContentWidth + 28))
    Accessible.name: name + ": " + text
    onClicked: Pick.font(name, value, monospaced, f => control.picked(App.fontText(f)))
}
