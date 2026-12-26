import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

FocusScope {
    id: page
    property string pageId
    property string tab: "general"
    readonly property var settings: App.settingsPage
    readonly property var tabs: settings.tabs
    function shown() { settings.shown() }
    PageScroll {
        anchors.fill: parent
        maximum: 860
        PageHeader { Layout.fillWidth: true; Layout.topMargin: Theme.pageTop; title: App.tr("Settings"); subtitle: App.tr("Changes are saved immediately") }
        ChipRow { Layout.fillWidth: true; name: App.tr("Settings"); options: page.tabs.map(t => ({value: t.id, label: t.title})); value: page.tab; onPicked: v => page.tab = v }
        FormView { Layout.fillWidth: true; form: page.settings; sections: (page.tabs.find(t => t.id === page.tab) ?? page.tabs[0]).sections }
    }
}
