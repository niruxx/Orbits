import QtQuick
import Orbits.Backend

// Text drawn with a font file by the isolated font worker. fontSpec: {path|family|item, face, variations, features}
Item {
    id: sample
    property var fontSpec: ({})
    property string text: "Aa"
    property int size: 24
    property color color: Theme.text
    property bool center: false
    property bool wrap: false
    readonly property real ratio: Screen.devicePixelRatio
    readonly property bool known: !!(fontSpec.path || fontSpec.family || fontSpec.item)
    implicitHeight: image.status === Image.Ready ? Math.min(image.implicitHeight / ratio, 1000) : size * 1.5
    clip: true
    Accessible.role: Accessible.StaticText
    Accessible.name: text
    Preview {
        id: preview
        source: sample.known && sample.text !== "" ? App.fontSource(Object.assign({text: sample.text.slice(0, 2000), width: sample.wrap ? Math.max(1, Math.min(2040, Math.round(sample.width * sample.ratio / 16) * 16)) : 0, size: Math.max(8, Math.min(96, Math.round(sample.size * sample.ratio))), color: "#" + Theme.hex(sample.color)}, sample.fontSpec)) : ""
    }
    Image {
        id: image
        x: sample.center ? Math.max(0, (sample.width - width) / 2) : -8 / sample.ratio  // the worker leaves a margin for overhanging glyphs
        anchors.verticalCenter: parent.verticalCenter
        source: preview.url
        width: implicitWidth / sample.ratio
        height: implicitHeight / sample.ratio
        asynchronous: true
        cache: false
    }
    Txt { anchors.verticalCenter: parent.verticalCenter; visible: preview.status === "error" || !sample.known; text: App.tr("No preview available"); color: Theme.faint; font.pixelSize: Theme.small }
}
