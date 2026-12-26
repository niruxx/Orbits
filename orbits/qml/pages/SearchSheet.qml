import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    readonly property var search: App.search
    title: App.tr("Search Orbits")
    subtitle: App.tr("Searches installed items. Use each store's search to discover more.")
    preferredWidth: 640
    function show(text) { field.text = text; search.setQuery(text); search.open(); open(); field.forceActiveFocus() }
    function go(index) { const r = search.rows.get(index); if (r.key) { close(); search.activate(r.key) } }
    SearchField {
        id: field
        Layout.fillWidth: true
        delay: 80
        placeholderText: App.tr("Wallpapers, themes, fonts and Looks…")
        onSearched: t => { sheet.search.setQuery(t); list.currentIndex = 0 }
        onAccepted: { sheet.search.setQuery(text); sheet.go(Math.max(0, list.currentIndex)) }
        Keys.onDownPressed: list.incrementCurrentIndex()
        Keys.onUpPressed: list.decrementCurrentIndex()
    }
    ListView {
        id: list
        Layout.fillWidth: true
        Layout.preferredHeight: 380
        clip: true
        model: sheet.search.rows
        currentIndex: 0
        boundsBehavior: Flickable.StopAtBounds
        T.ScrollBar.vertical: Bar {}
        SmoothWheel { view: list }
        EmptyState { anchors.fill: parent; visible: list.count === 0; icon: "search"; title: App.tr("Nothing Found"); text: App.tr("Try another name.") }
        delegate: T.ItemDelegate {
            id: row
            required property int index
            required property string title
            required property string subtitle
            required property string symbol
            width: list.width
            height: 50
            focusPolicy: Qt.NoFocus
            Accessible.name: title + ", " + subtitle
            onClicked: sheet.go(index)
            contentItem: RowLayout {
                spacing: 12
                Icon { Layout.leftMargin: 12; name: row.symbol; size: 18; color: Theme.muted }
                ColumnLayout { Layout.fillWidth: true; spacing: 1; Txt { Layout.fillWidth: true; text: row.title; font.weight: Font.Medium } Txt { Layout.fillWidth: true; text: row.subtitle; muted: true; font.pixelSize: 12 } }
            }
            background: Rectangle { radius: Theme.radius; color: row.ListView.isCurrentItem ? Theme.selection : row.hovered ? Theme.hover : Theme.clear(Theme.hover) }
        }
    }
}
