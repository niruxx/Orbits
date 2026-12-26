import QtQuick
import QtQuick.Layouts
import Orbits.Backend

// Draws sections of described rows for `form` (values, setValue(key, value), trigger(action)).
ColumnLayout {
    id: view
    property var form
    property var sections: []
    property var pictures: null   // supplies library images to image rows
    spacing: 24
    function shown(row) {
        if (!row.when) return true
        for (const key in row.when) if (!row.when[key].includes(form.values[key])) return false
        return true
    }
    Repeater {
        model: view.sections
        Section {
            id: section
            required property var modelData
            Layout.fillWidth: true
            title: modelData.title
            subtitle: modelData.subtitle
            Repeater {
                model: section.modelData.rows
                FormRow { required property var modelData; required property int index; spec: modelData; form: view.form; first: index === 0; visible: view.shown(modelData) }
            }
        }
    }
}
