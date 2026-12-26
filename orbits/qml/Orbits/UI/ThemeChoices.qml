import QtQuick

// Installed login themes with their own preview pictures.
Flow {
    id: flow
    property var options: []
    property var value
    signal picked(var value)
    spacing: 14
    padding: 4
    Repeater {
        model: flow.options
        ItemCard {
            required property var modelData
            width: 184
            ratio: 1.6
            image: modelData.preview ? "local:" + modelData.preview : ""
            title: modelData.label
            subtitle: modelData.detail
            current: modelData.value === flow.value
            fallback: "user"
            activeFocusOnTab: true
            Keys.onReturnPressed: activated()
            onActivated: flow.picked(modelData.value)
        }
    }
}
