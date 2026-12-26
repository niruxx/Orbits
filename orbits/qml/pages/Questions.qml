import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

// Confirmation dialogs asked by the controllers, one at a time.
Sheet {
    id: sheet
    property var queue: []
    property var current: null
    property string choice
    preferredWidth: 480
    closePolicy: Sheet.CloseOnEscape
    function ask(id, title, text, buttons, cancel) { queue.push({id: id, title: title, text: text, buttons: buttons, cancel: cancel}); if (!opened && !current) next() }
    function next() { if (!queue.length) return; current = queue.shift(); choice = ""; title = current.title; open() }
    onClosed: { const c = current; current = null; if (c) App.answer(c.id, choice); if (!current) next() }
    Txt { Layout.fillWidth: true; text: sheet.current?.text ?? ""; wrapMode: Text.Wrap; lineHeight: 1.25; color: Theme.muted }
    footer: [
        Item { Layout.fillWidth: true },
        AppButton { text: sheet.current?.cancel ?? ""; focus: true; onClicked: sheet.close() },
        Repeater {
            model: sheet.current?.buttons ?? []
            AppButton { required property var modelData; text: modelData.label; kind: modelData.style; onClicked: { sheet.choice = modelData.id; sheet.close() } }
        }
    ]
}
