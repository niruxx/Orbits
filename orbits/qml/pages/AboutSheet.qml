import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Sheet {
    id: sheet
    title: App.tr("About Orbits")
    preferredWidth: 480
    ColumnLayout {
        Layout.fillWidth: true
        spacing: 6
        Image { Layout.alignment: Qt.AlignHCenter; source: App.icon; sourceSize: Qt.size(192, 192); Layout.preferredWidth: 96; Layout.preferredHeight: 96; mipmap: true }
        Txt { Layout.alignment: Qt.AlignHCenter; text: "Orbits " + App.version; font { pixelSize: 18; weight: Font.Bold } }
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; muted: true; wrapMode: Text.Wrap; text: App.tr("Discover wallpapers and fonts, and make your login screen your own.") }
        Txt { Layout.alignment: Qt.AlignHCenter; muted: true; font.pixelSize: 13; text: "niruxx · GPL-3.0" }
    }
    Section {
        Layout.fillWidth: true
        title: App.tr("Sources")
        Repeater {
            model: [["KDE Store", "https://store.kde.org"], ["Wallhaven", "https://wallhaven.cc"], ["Bing", "https://www.bing.com"], ["NASA APOD", "https://apod.nasa.gov"], ["Openverse", "https://openverse.org"], ["Google Fonts", "https://fonts.google.com"], ["Fontsource", "https://fontsource.org"], ["Nerd Fonts", "https://www.nerdfonts.com"]]
            SettingRow { required property var modelData; required property int index; first: index === 0; label: modelData[0]; IconButton { symbol: "external"; text: App.tr("Open in Browser"); onClicked: App.openUrl(modelData[1]) } }
        }
    }
    footer: [AppButton { text: App.tr("Website"); symbol: "external"; onClicked: App.openUrl("https://github.com/niruxx/Orbits") }, AppButton { text: App.tr("Report an Issue"); onClicked: App.openUrl("https://github.com/niruxx/Orbits/issues") }, Item { Layout.fillWidth: true }]
}
