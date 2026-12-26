import QtQuick
import QtQuick.Templates as T
import Orbits.Backend

T.Button {
    id: control
    property string value
    property string name
    signal picked(string value)
    implicitWidth: 104
    implicitHeight: Theme.control
    opacity: enabled ? 1 : 0.45
    Accessible.name: name + ": " + value
    onClicked: Pick.color(name, value || "#808080", c => control.picked(c))
    Keys.onReturnPressed: click()
    contentItem: Row {
        leftPadding: 10
        spacing: 9
        Rectangle { anchors.verticalCenter: parent.verticalCenter; width: 18; height: 18; radius: 9; color: control.value || "transparent"; border { width: 1; color: Theme.border } }
        Txt { anchors.verticalCenter: parent.verticalCenter; text: control.value ? control.value.toUpperCase() : App.tr("Choose"); font { pixelSize: 13; features: ({"tnum": 1}) } }
    }
    background: Rectangle { radius: Theme.radius; color: control.down ? Theme.pressed : control.hovered ? Theme.hover : Theme.field; border { width: 1; color: Theme.border } FocusRing { target: control } }
}
