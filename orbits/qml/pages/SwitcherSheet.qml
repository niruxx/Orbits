import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    readonly property var backend: App.switcher
    title: App.tr("Quick Switcher")
    preferredWidth: 440
    Section {
        Layout.fillWidth: true
        title: App.tr("Looks")
        subtitle: looks.count ? "" : App.tr("Save a Look first to switch to it here.")
        Repeater {
            id: looks
            model: sheet.backend.looks
            SettingRow { required property string key; required property string title; required property int index; first: index === 0; label: title; AppButton { text: App.tr("Apply"); onClicked: sheet.backend.applyLook(key) } }
        }
    }
    Section {
        Layout.fillWidth: true
        title: App.tr("Wallpaper")
        SettingRow { first: true; label: App.tr("Wallpaper Rotation"); Toggle { name: App.tr("Wallpaper Rotation"); checked: sheet.backend.rotation; onToggled: { const v = checked; checked = Qt.binding(() => sheet.backend.rotation); sheet.backend.setRotation(v) } } }
        SettingRow { label: App.tr("Next Wallpaper"); AppButton { text: App.tr("Switch"); symbol: "refresh"; busy: sheet.backend.busy; enabled: !busy; onClicked: sheet.backend.nextWallpaper() } }
    }
}
