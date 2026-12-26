import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

Rectangle {
    id: welcome
    signal done(string page)
    property int step: 0
    readonly property var steps: [
        {title: App.tr("Welcome to Orbits"), body: App.tr("Your desktop, beautifully curated. Discover wallpapers, build a collection and make your login screen your own.")},
        {icon: "globe", title: App.tr("Discover"), body: App.tr("Browse thousands of wallpapers from the community."), features: [["bag", "KDE Store", App.tr("The same catalogue Plasma's “Get New Wallpapers” uses")], ["image", "Wallhaven", App.tr("Hand-picked, high resolution, searchable")], ["sun", "Bing Daily", App.tr("A stunning new photograph every day")]]},
        {icon: "library", title: App.tr("Your Library"), body: App.tr("Install and uninstall with one click."), features: [["download", App.tr("Install"), App.tr("Packages are unpacked, light and dark variants detected")], ["monitor", App.tr("Apply"), App.tr("Set your desktop wallpaper from the Library")]]},
        {icon: "font", title: App.tr("Fonts"), body: App.tr("Find the perfect typeface and use it everywhere."), features: [["font", "Google Fonts", App.tr("2,000+ open-source families with live previews")], ["code", "Nerd Fonts", App.tr("Icon-patched developer fonts for your terminal")], ["check", App.tr("Apply"), App.tr("Interface, documents, monospace — and the login screen")]]},
        {icon: "palette", title: App.tr("Themes"), body: App.tr("Restyle every corner of your desktop — from boot to apps."), features: [["window", App.tr("Apps and desktop"), App.tr("GTK, Plasma and GNOME Shell themes and colors")], ["icons", App.tr("Icons and Cursors"), App.tr("Previewed with real icons and pointers before you apply")], ["power", App.tr("Boot Splash"), App.tr("Plymouth animations, with the initramfs rebuilt for you")]]},
        {icon: "lock", title: App.tr("Login Screen"), body: App.tr("Customize GDM, SDDM or Plasma Login Manager with a live preview."), features: [["image", App.tr("Backgrounds"), App.tr("Images with blur and dim, or solid colors")], ["palette", App.tr("Style"), App.tr("Accent color, fonts, icons, pointers and clock")], ["shield", App.tr("Safe"), App.tr("Originals are backed up; one click restores them")]]},
        {icon: "check", title: App.tr("You're All Set"), body: App.tr("Where would you like to start?"), start: true}]
    readonly property var current: steps[step]
    color: Theme.background
    radius: Theme.windowRadius
    focus: true
    function next() { if (step === steps.length - 1) done(""); else step++ }
    Keys.onRightPressed: next()
    Keys.onLeftPressed: if (step > 0) step--
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; hoverEnabled: true }
    WindowDrag { width: parent.width; height: 64 }
    IconButton { x: 16; y: 16; visible: welcome.step > 0; symbol: "chevron-left"; text: App.tr("Back"); onClicked: welcome.step-- }
    AppButton { anchors { right: parent.right; top: parent.top; margins: 16; rightMargin: Theme.controlsWidth } kind: "flat"; text: App.tr("Skip"); visible: !welcome.current.start; onClicked: welcome.done("") }
    ColumnLayout {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -30
        width: Math.min(parent.width - 48, 480)
        spacing: 14
        Image { visible: welcome.step === 0; Layout.alignment: Qt.AlignHCenter; source: App.icon; sourceSize: Qt.size(320, 320); Layout.preferredWidth: 160; Layout.preferredHeight: 160; mipmap: true }
        Icon { visible: welcome.step > 0; Layout.alignment: Qt.AlignHCenter; name: welcome.current.icon ?? ""; size: 52; color: Theme.accentText }
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: welcome.current.title; font { pixelSize: 30; weight: Font.Bold } wrapMode: Text.Wrap }
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: welcome.current.body; muted: true; font.pixelSize: 15; wrapMode: Text.Wrap; lineHeight: 1.25 }
        Section {
            Layout.fillWidth: true
            Layout.topMargin: 10
            visible: !!welcome.current.features
            Repeater { model: welcome.current.features ?? []; SettingRow { required property var modelData; required property int index; first: index === 0; symbol: modelData[0]; label: modelData[1]; subtitle: modelData[2] } }
        }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 10
            visible: !!welcome.current.start
            spacing: 12
            AppButton { symbol: "image"; text: App.tr("Wallpapers"); onClicked: welcome.done("kde") }
            AppButton { symbol: "font"; text: App.tr("Fonts"); onClicked: welcome.done("google-fonts") }
            AppButton { symbol: "user"; text: App.tr("Login Screen"); onClicked: welcome.done("gdm") }
        }
    }
    ColumnLayout {
        anchors { bottom: parent.bottom; bottomMargin: 32; horizontalCenter: parent.horizontalCenter }
        spacing: 18
        AppButton { Layout.alignment: Qt.AlignHCenter; implicitWidth: 160; implicitHeight: 40; kind: "primary"; text: welcome.current.start ? App.tr("Get Started") : App.tr("Next"); focus: true; onClicked: welcome.next() }
        Row { Layout.alignment: Qt.AlignHCenter; spacing: 8; Repeater { model: welcome.steps.length; Rectangle { required property int index; width: 7; height: 7; radius: 4; color: index === welcome.step ? Theme.accent : Theme.pressed } } }
    }
}
