import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

ColumnLayout {
    id: section
    property string sectionId
    property bool single: false
    readonly property var info: App.homePage.section(sectionId)
    readonly property var browse: App.homePage.browse(sectionId)
    readonly property bool wide: info.kind === "wallpaper"
    readonly property int columns: Math.max(1, Math.floor((width + 9) / (wide ? 250 : 236)))
    readonly property real cardWidth: Math.floor((width - (columns - 1) * 18) / columns)
    readonly property int limit: single ? columns * 5 : columns
    spacing: 12
    Component.onCompleted: browse.ensureLoaded()
    RowLayout {
        Layout.fillWidth: true
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Txt { text: section.info.title; font { pixelSize: 17; weight: Font.DemiBold } Accessible.role: Accessible.Heading }
            Txt { Layout.fillWidth: true; text: section.info.subtitle; muted: true; font.pixelSize: 13 }
        }
        AppButton { kind: "flat"; text: App.tr("See All"); onClicked: App.navigate(section.info.page) }
    }
    EmptyState {
        Layout.fillWidth: true
        implicitHeight: 150
        visible: section.browse.rows.count === 0
        busy: section.browse.state === "loading"
        icon: section.browse.state === "error" ? "wifi-off" : "search"
        title: busy ? "" : section.browse.state === "error" ? App.tr("Couldn't Load") : App.tr("Nothing Found")
        text: busy ? "" : section.browse.error
        action: section.browse.state === "error" ? App.tr("Try Again") : ""
        onTriggered: section.browse.reload()
    }
    Flow {
        Layout.fillWidth: true
        spacing: 18
        Repeater {
            model: section.browse.rows
            Loader {
                id: slot
                required property int index
                required property string key
                required property string title
                required property string author
                required property string image
                required property bool installed
                required property bool busy
                required property real progress
                active: index < section.limit
                visible: active
                sourceComponent: PackageCard {
                    width: section.cardWidth
                    image: slot.image; title: slot.title; subtitle: slot.author; installed: slot.installed; busy: slot.busy; progress: slot.progress
                    kind: section.info.kind
                    onOpened: section.browse.openDetail(slot.key)
                    onInstall: section.browse.install(slot.key)
                    onApply: section.browse.apply(slot.key)
                }
            }
        }
    }
}
