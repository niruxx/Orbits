import QtQuick
import Orbits.Backend
import Orbits.UI

// Real icons, pointers or colors of an installed theme.
Rectangle {
    id: sample
    property var samples: []
    property var swatches: []
    color: swatches.length ? swatches[0] : Theme.surface
    Row {
        anchors.centerIn: parent
        spacing: Math.max(4, Math.min(12, (sample.width - 24 - 7 * 28) / 6))
        Repeater { model: sample.samples; Item { id: slot; required property string modelData; width: 28; height: 28; visible: preview.status !== "error"; Preview { id: preview; source: slot.modelData; size: 96 } Image { anchors.fill: parent; source: preview.url; asynchronous: true; fillMode: Image.PreserveAspectFit; mipmap: true } } }
    }
    Row {
        anchors.centerIn: parent
        Repeater { model: sample.swatches.slice(1); Rectangle { required property string modelData; width: 26; height: 26; radius: 13; color: modelData; border { width: 2; color: sample.color } } }
    }
    Corners { anchors.fill: parent }
}
