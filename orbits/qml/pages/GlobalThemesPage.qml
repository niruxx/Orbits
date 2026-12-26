import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    readonly property var themes: App.globalThemes
    function shown() { themes.shown() }
    function refresh() { themes.shown() }
    ColumnLayout {
        anchors { fill: parent; leftMargin: Theme.margin; rightMargin: Theme.margin; topMargin: 22 }
        spacing: 16
        PageHeader { Layout.fillWidth: true; title: App.tr("Global Themes"); subtitle: App.tr("Complete Plasma looks installed on this system") }
        Banner { Layout.fillWidth: true; text: App.tr("Global Themes contain code that runs in your session. Orbits applies the ones your system already has and never downloads them.") }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            CardGrid {
                id: grid
                anchors { fill: parent; rightMargin: -gutter }
                focus: true
                itemWidth: 290
                ratio: 1.75
                model: page.themes.rows
                onOpened: index => page.themes.apply(model.get(index).key)
                delegate: ItemCard { required property int index; required property string key; required property var model; required title; required image; width: grid.cardWidth; ratio: grid.ratio; subtitle: key; fallback: "looks"; badge: model.current ? App.tr("In Use") : ""; action: model.current ? "" : App.tr("Apply"); actionSymbol: "check"; current: GridView.isCurrentItem && grid.activeFocus; onActivated: grid.currentIndex = index; onTriggered: page.themes.apply(key) }
            }
            EmptyState { anchors.fill: parent; visible: grid.count === 0; icon: "looks"; title: page.themes.supported ? App.tr("No Global Themes Installed") : App.tr("Needs KDE Plasma"); text: page.themes.supported ? "" : App.tr("Global Themes can only be applied in a Plasma session.") }
        }
    }
}
