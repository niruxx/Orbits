import QtQuick
import QtQuick.Templates as T

T.ToolTip {
    id: tip
    property bool shown: false
    visible: shown && text !== ""
    delay: 600
    x: parent ? (parent.width - implicitWidth) / 2 : 0
    y: parent ? parent.height + 6 : 0
    margins: 6
    padding: 8
    implicitWidth: contentItem.implicitWidth + 16
    implicitHeight: contentItem.implicitHeight + 12
    contentItem: Txt { text: tip.text; font.pixelSize: Theme.small; verticalAlignment: Text.AlignVCenter }
    background: Rectangle { color: Theme.popup; radius: Theme.radiusSmall; border { width: 1; color: Theme.border } }
}
