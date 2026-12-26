import QtQuick
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var browse: App.browse(pageId)
    function shown() { browse.ensureLoaded() }
    function refresh() { browse.reload() }
    function focusSearch() { view.focusSearch() }
    Catalogue {
        id: view
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: Theme.pageTop }
        browse: page.browse
        title: page.browse.title
        subtitle: page.browse.subtitle
    }
}
