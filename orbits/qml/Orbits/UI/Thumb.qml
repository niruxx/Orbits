import QtQuick
import QtQuick.Shapes
import Orbits.Backend

// An untrusted image, decoded in isolation, with rounded corners painted in the color behind it.
Item {
    id: thumb
    property string source
    property int decode: 640
    property int radius: Theme.radiusLarge
    property color behind: Theme.background
    property int fillMode: Image.PreserveAspectCrop
    property string fallback: "image"
    property alias status: preview.status
    property bool rounded: true
    Preview { id: preview; source: thumb.source; size: thumb.decode }
    Rectangle { anchors.fill: parent; color: Theme.surface; visible: image.status !== Image.Ready || thumb.fillMode === Image.PreserveAspectFit }
    Icon { anchors.centerIn: parent; name: preview.status === "error" ? "warning" : thumb.fallback; size: 24; color: Theme.faint; visible: image.status !== Image.Ready && !image.source.toString().length }
    Image {
        id: image
        anchors.fill: parent
        source: preview.url
        asynchronous: true
        cache: false
        fillMode: thumb.fillMode
        smooth: true
        mipmap: true
        opacity: status === Image.Ready ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    }
    Corners { anchors.fill: parent; visible: thumb.rounded; radius: thumb.radius; color: thumb.behind }
}
