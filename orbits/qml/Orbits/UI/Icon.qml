import QtQuick

Item {
    id: icon
    property string name
    property color color: Theme.text
    property int size: Theme.icon
    implicitWidth: size
    implicitHeight: size
    Accessible.ignored: true
    Image {
        anchors.centerIn: parent
        width: icon.size
        height: icon.size
        sourceSize: Qt.size(Math.ceil(icon.size * Screen.devicePixelRatio), Math.ceil(icon.size * Screen.devicePixelRatio))
        source: icon.name ? "image://icon/" + icon.name + "/" + Theme.hex(icon.color) : ""
        fillMode: Image.PreserveAspectFit
    }
}
