import QtQuick

// options: [{value, label, icon?}]
Flow {
    id: row
    property var options: []
    property var value
    property string name
    signal picked(var value)
    spacing: 8
    Accessible.role: Accessible.Grouping
    Accessible.name: name
    Repeater {
        model: row.options
        Chip {
            required property var modelData
            text: modelData.label
            symbol: modelData.icon ?? ""
            checked: modelData.value === row.value
            onClicked: row.picked(modelData.value)
        }
    }
}
