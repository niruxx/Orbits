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
    readonly property Item active: { tabs.count; return tabs.itemAt(options.findIndex(o => o.value === value)) }
    Rectangle {
        visible: !!control.active
        x: row.x + (control.active?.x ?? 0)
        y: row.y
        width: control.active?.width ?? 0
        height: row.height
        radius: Theme.radiusSmall
        color: Theme.mix(Theme.background, Theme.accent, Theme.dark ? 0.2 : 0.16)
        Behavior on x { enabled: control.visible; NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
        Behavior on width { enabled: control.visible; NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
    }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 2
        Repeater {
            id: tabs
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
                    color: tab.hovered && !tab.current ? Theme.hover : Theme.clear(Theme.hover)
                    FocusRing { target: tab; inset: -1 }
                }
            }
        }
    }
}
