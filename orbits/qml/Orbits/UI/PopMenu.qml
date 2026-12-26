import QtQuick
import QtQuick.Templates as T

// entries: [{id, label, icon?, danger?, checked?}]
T.Menu {
    id: menu
    property var entries: []
    signal picked(string id)
    margins: 8
    padding: 4
    implicitWidth: 236
    implicitHeight: contentItem.implicitHeight + 8
    contentItem: ListView {
        implicitHeight: contentHeight
        model: menu.contentModel
        currentIndex: menu.currentIndex
        interactive: contentHeight > height
        clip: true
    }
    background: PopupFrame {}
    Instantiator {
        model: menu.entries
        delegate: T.MenuItem {
            id: item
            required property var modelData
            readonly property color foreground: modelData.danger ? Theme.danger : Theme.text
            implicitWidth: 228
            implicitHeight: 34
            text: modelData.label
            onTriggered: menu.picked(modelData.id)
            contentItem: Row {
                leftPadding: 10
                spacing: 10
                Icon { visible: name !== ""; anchors.verticalCenter: parent.verticalCenter; name: item.modelData.icon ?? ""; size: 16; color: item.foreground }
                Txt { anchors.verticalCenter: parent.verticalCenter; width: 190; text: item.text; color: item.foreground }
            }
            background: Rectangle { radius: Theme.radiusSmall; color: item.highlighted ? Theme.hover : "transparent" }
        }
        onObjectAdded: (index, object) => menu.insertItem(index, object)
        onObjectRemoved: (index, object) => menu.removeItem(object)
    }
}
