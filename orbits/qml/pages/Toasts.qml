import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Column {
    id: toasts
    spacing: 8
    width: Math.min(parent.width - 32, 560)
    function show(id, text, seconds, button) {
        while (list.count > 2) drop(0)
        list.append({toastId: id, message: text, seconds: seconds, button: button})
    }
    function drop(index) { App.toastClosed(list.get(index).toastId); list.remove(index) }
    function close(id) { for (let i = 0; i < list.count; i++) if (list.get(i).toastId === id) { drop(i); return } }
    ListModel { id: list }
    Repeater {
        model: list
        Rectangle {
            id: toast
            required property int toastId
            required property string message
            required property real seconds
            required property string button
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(toasts.width, row.implicitWidth + 28)
            implicitHeight: row.implicitHeight + 18
            radius: Theme.radius + 2
            color: Theme.popup
            border { width: 1; color: Theme.border }
            Accessible.role: Accessible.AlertMessage
            Accessible.name: message
            HoverHandler { id: hover }
            Timer { interval: Math.max(1, toast.seconds) * 1000; running: !hover.hovered; onTriggered: toasts.close(toast.toastId) }
            NumberAnimation on opacity { from: 0; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
            RowLayout {
                id: row
                anchors { fill: parent; leftMargin: 16; rightMargin: 8; topMargin: 9; bottomMargin: 9 }
                spacing: 10
                Txt { Layout.fillWidth: true; Layout.maximumWidth: 440; text: toast.message; wrapMode: Text.Wrap; maximumLineCount: 5; elide: Text.ElideRight }
                AppButton { visible: toast.button !== ""; kind: "flat"; implicitHeight: 30; text: toast.button; onClicked: { App.toastAction(toast.toastId); toasts.close(toast.toastId) } }
                IconButton { implicitWidth: 28; implicitHeight: 28; symbolSize: 14; symbol: "close"; text: App.tr("Dismiss"); onClicked: toasts.close(toast.toastId) }
            }
        }
    }
}
