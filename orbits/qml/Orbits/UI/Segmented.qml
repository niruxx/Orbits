import QtQuick
import QtQuick.Templates as T

// options: [{value, label, icon?}]
Rectangle {
    id: control
    property var options: []
    property var value
    property string name
    signal picked(var value)
    implicitWidth: row.implicitWidth + 6
    implicitHeight: Theme.control
    radius: Theme.radius
    color: Theme.field
    border { width: 1; color: Theme.border }
    Accessible.role: Accessible.PageTabList
    Accessible.name: name
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 2
        Repeater {
            model: control.options
            T.Button {
                id: tab
                required property var modelData
                readonly property bool current: modelData.value === control.value
                height: Theme.control - 6
                implicitWidth: label.implicitWidth + 28
                Accessible.role: Accessible.PageTab
                Accessible.name: modelData.label
                Accessible.selected: current
                Keys.onReturnPressed: click()
                onClicked: control.picked(modelData.value)
                contentItem: Txt { id: label; text: tab.modelData.label; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; color: tab.current ? Theme.accentText : Theme.text; font.weight: tab.current ? Font.DemiBold : Font.Medium }
                background: Rectangle {
                    radius: Theme.radiusSmall
                    color: tab.current ? Theme.mix(Theme.background, Theme.accent, Theme.dark ? 0.2 : 0.16) : tab.hovered ? Theme.hover : "transparent"
                    FocusRing { target: tab; inset: -1 }
                }
            }
        }
    }
}
