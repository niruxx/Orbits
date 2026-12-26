import QtQuick
import QtQuick.Templates as T

// options: [{value, label}]; emits picked(value) for user choices only.
T.ComboBox {
    id: control
    property var options: []
    property var value
    property string name
    signal picked(var value)
    implicitWidth: 190
    implicitHeight: Theme.control + 2
    leftPadding: 14
    rightPadding: 34
    model: options
    textRole: "label"
    valueRole: "value"
    opacity: enabled ? 1 : 0.5
    currentIndex: options.findIndex(o => o.value === value)
    Accessible.name: name ? name + ": " + displayText : displayText
    onActivated: index => { const v = options[index].value; currentIndex = Qt.binding(() => options.findIndex(o => o.value === value)); picked(v) }
    contentItem: Txt { text: control.displayText; verticalAlignment: Text.AlignVCenter }
    indicator: Icon { x: control.width - width - 12; anchors.verticalCenter: parent.verticalCenter; name: "chevron-down"; size: 16; color: Theme.muted }
    background: Rectangle {
        radius: Theme.radius
        color: control.down ? Theme.pressed : control.hovered ? Theme.hover : Theme.field
        border { width: 1; color: Theme.border }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        FocusRing { target: control }
    }
    delegate: T.ItemDelegate {
        id: option
        required property int index
        required property var modelData
        width: ListView.view ? ListView.view.width : 0
        height: 34
        highlighted: control.highlightedIndex === index
        Accessible.name: modelData.label
        contentItem: Txt { leftPadding: 10; rightPadding: 26; text: option.modelData.label; verticalAlignment: Text.AlignVCenter; font.weight: control.currentIndex === option.index ? Font.DemiBold : Font.Normal }
        background: Rectangle {
            radius: Theme.radiusSmall
            color: option.highlighted ? Theme.hover : Theme.clear(Theme.hover)
            Icon { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } name: "check"; size: 14; color: Theme.accentText; visible: control.currentIndex === option.index }
        }
    }
    popup: T.Popup {
        y: control.height + 4
        width: Math.max(control.width, 180)
        height: Math.min(contentItem.implicitHeight + 8, 360)
        margins: 8
        transformOrigin: T.Popup.Top
        enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.fast; easing.type: Easing.OutCubic } NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic } }
        exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.fast; easing.type: Easing.OutCubic } }
        padding: 4
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: control.delegateModel
            currentIndex: control.highlightedIndex
            boundsBehavior: Flickable.StopAtBounds
            T.ScrollBar.vertical: Bar {}
        }
        background: PopupFrame {}
    }
}
