import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import Orbits.Backend
import Orbits.UI

Rectangle {
    id: welcome
    signal done(string page)
    property int step: 0          // where the user is
    property int shownStep: 0     // what is drawn; follows once the old page has left
    property int direction: 1
    property bool leaving: false
    readonly property bool animated: !App.appearance.reduce_motion
    readonly property var steps: [
        {title: App.tr("Welcome to Orbits"), body: App.tr("Your desktop, beautifully curated. Discover wallpapers, build a collection and make your login screen your own.")},
        {icon: "globe", title: App.tr("Discover"), body: App.tr("Browse thousands of wallpapers from the community."), features: [["bag", "KDE Store", App.tr("The same catalogue Plasma's “Get New Wallpapers” uses")], ["image", "Wallhaven", App.tr("Hand-picked, high resolution, searchable")], ["sun", "Bing Daily", App.tr("A stunning new photograph every day")]]},
        {icon: "library", title: App.tr("Your Library"), body: App.tr("Install and uninstall with one click."), features: [["download", App.tr("Install"), App.tr("Packages are unpacked, light and dark variants detected")], ["monitor", App.tr("Apply"), App.tr("Set your desktop wallpaper from the Library")]]},
        {icon: "font", title: App.tr("Fonts"), body: App.tr("Find the perfect typeface and use it everywhere."), features: [["font", "Google Fonts", App.tr("2,000+ open-source families with live previews")], ["code", "Nerd Fonts", App.tr("Icon-patched developer fonts for your terminal")], ["check", App.tr("Apply"), App.tr("Interface, documents, monospace — and the login screen")]]},
        {icon: "palette", title: App.tr("Themes"), body: App.tr("Restyle every corner of your desktop — from boot to apps."), features: [["window", App.tr("Apps and desktop"), App.tr("GTK, Plasma and GNOME Shell themes and colors")], ["icons", App.tr("Icons and Cursors"), App.tr("Previewed with real icons and pointers before you apply")], ["power", App.tr("Boot Splash"), App.tr("Plymouth animations, with the initramfs rebuilt for you")]]},
        {icon: "lock", title: App.tr("Login Screen"), body: App.tr("Customize GDM, SDDM or Plasma Login Manager with a live preview."), features: [["image", App.tr("Backgrounds"), App.tr("Images with blur and dim, or solid colors")], ["palette", App.tr("Style"), App.tr("Accent color, fonts, icons, pointers and clock")], ["shield", App.tr("Safe"), App.tr("Originals are backed up; one click restores them")]]},
        {icon: "check", title: App.tr("You're All Set"), body: App.tr("Where would you like to start?"), start: true}]
    readonly property var current: steps[shownStep]
    readonly property bool last: step === steps.length - 1
    color: Theme.background
    radius: Theme.windowRadius
    focus: true
    function next() { if (last) leave(""); else step++ }
    function leave(page) { if (leaving) return; leaving = true; exit.page = page; exit.start() }
    onStepChanged: { direction = step > shownStep ? 1 : -1; turn.restart() }
    Component.onCompleted: { arrive.start(); forward.forceActiveFocus() }
    Keys.onRightPressed: next()
    Keys.onLeftPressed: if (step > 0) step--
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; hoverEnabled: true }

    SequentialAnimation {
        id: turn
        ParallelAnimation {
            NumberAnimation { target: content; property: "opacity"; to: 0; duration: Theme.fast; easing.type: Easing.InCubic }
            NumberAnimation { target: slide; property: "x"; to: -36 * welcome.direction; duration: Theme.fast; easing.type: Easing.InCubic }
        }
        ScriptAction { script: { welcome.shownStep = welcome.step; slide.x = 48 * welcome.direction; badge.scale = 0.6 } }
        ParallelAnimation {
            NumberAnimation { target: content; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
            NumberAnimation { target: slide; property: "x"; to: 0; duration: Theme.slow; easing.type: Easing.OutCubic }
            NumberAnimation { target: badge; property: "scale"; to: 1; duration: Theme.slow; easing.type: Easing.OutBack }
        }
    }
    ParallelAnimation {
        id: arrive
        NumberAnimation { target: content; property: "opacity"; from: 0; to: 1; duration: Theme.slow * 2; easing.type: Easing.OutCubic }
        NumberAnimation { target: badge; property: "scale"; from: 0.5; to: 1; duration: Theme.slow * 2; easing.type: Easing.OutBack }
        NumberAnimation { target: orbits; property: "scale"; from: 0.4; to: 1; duration: Theme.slow * 3; easing.type: Easing.OutCubic }
        NumberAnimation { target: controls; property: "opacity"; from: 0; to: 1; duration: Theme.slow * 3; easing.type: Easing.InCubic }
    }
    SequentialAnimation {
        id: exit
        property string page
        ParallelAnimation {
            NumberAnimation { target: welcome; property: "opacity"; to: 0; duration: Theme.normal; easing.type: Easing.InCubic }
            NumberAnimation { target: orbits; property: "scale"; to: 1.6; duration: Theme.normal; easing.type: Easing.InCubic }
        }
        ScriptAction { script: welcome.done(exit.page) }
    }

    // A slow night sky behind everything: a glow, twinkling stars and orbits around the icon.
    Item {
        id: sky
        anchors.fill: parent
        clip: true
        Repeater {
            model: 28
            Rectangle {
                id: star
                required property int index
                x: sky.width * ((index * 0.6180339) % 1)
                y: sky.height * ((index * 0.7548777 + 0.13) % 1)
                width: 2 + index % 2; height: width; radius: width / 2
                color: Theme.accentText
                opacity: 0.18
                SequentialAnimation on opacity {
                    running: welcome.animated
                    loops: Animation.Infinite
                    NumberAnimation { to: 0.6; duration: 1400 + star.index % 7 * 320; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 0.08; duration: 1700 + star.index % 5 * 380; easing.type: Easing.InOutSine }
                }
            }
        }
        Item {
            id: orbits
            x: sky.width / 2
            y: content.y + hero.y + hero.height / 2
            Behavior on y { enabled: !arrive.running; NumberAnimation { duration: Theme.slow; easing.type: Easing.OutCubic } }
            Shape {
                x: -260; y: -260; width: 520; height: 520
                ShapePath {
                    strokeWidth: -1
                    fillGradient: RadialGradient {
                        centerX: 260; centerY: 260; focalX: 260; focalY: 260; centerRadius: 260
                        GradientStop { position: 0; color: Qt.alpha(Theme.accent, 0.26) }
                        GradientStop { position: 1; color: Qt.alpha(Theme.accent, 0) }
                    }
                    PathAngleArc { centerX: 260; centerY: 260; radiusX: 260; radiusY: 260; startAngle: 0; sweepAngle: 360 }
                }
            }
            Repeater {
                model: [{size: 210, dot: 9, time: 11000}, {size: 320, dot: 6, time: 19000}, {size: 450, dot: 11, time: 31000}]
                Rectangle {
                    id: ring
                    required property var modelData
                    required property int index
                    x: -width / 2; y: -height / 2
                    width: modelData.size; height: width; radius: width / 2
                    color: "transparent"
                    border { width: 1; color: Qt.alpha(Theme.accentText, 0.26 - index * 0.06) }
                    rotation: 130 * index + 40
                    Rectangle { x: ring.width / 2 - width / 2; y: -height / 2; width: ring.modelData.dot; height: width; radius: width / 2; color: Theme.accent }
                    RotationAnimation on rotation { running: welcome.animated; loops: Animation.Infinite; from: 130 * ring.index + 40; to: from + (ring.index === 1 ? -360 : 360); duration: ring.modelData.time }
                }
            }
        }
    }

    WindowDrag { width: parent.width; height: 64 }
    IconButton { x: 16; y: 16; visible: welcome.step > 0; symbol: "chevron-left"; text: App.tr("Back"); onClicked: welcome.step-- }
    AppButton { anchors { right: parent.right; top: parent.top; margins: 16; rightMargin: Theme.controlsWidth } kind: "flat"; text: App.tr("Skip"); visible: !welcome.last; onClicked: welcome.leave("") }
    ColumnLayout {
        id: content
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -30
        width: Math.min(parent.width - 48, 480)
        spacing: 14
        transform: Translate { id: slide }
        Item {
            id: hero
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: 160
            implicitHeight: welcome.shownStep === 0 ? 160 : 72
            Item {
                id: badge
                anchors.fill: parent
                Image { anchors.fill: parent; visible: welcome.shownStep === 0; source: App.icon; sourceSize: Qt.size(320, 320); mipmap: true }
                Icon { anchors.centerIn: parent; visible: welcome.shownStep > 0; name: welcome.current.icon ?? ""; size: 52; color: Theme.accentText }
            }
            transform: Translate { id: float }
            SequentialAnimation {
                running: welcome.animated
                loops: Animation.Infinite
                NumberAnimation { target: float; property: "y"; to: -5; duration: 1900; easing.type: Easing.InOutSine }
                NumberAnimation { target: float; property: "y"; to: 5; duration: 1900; easing.type: Easing.InOutSine }
            }
        }
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: welcome.current.title; font { pixelSize: 30; weight: Font.Bold } wrapMode: Text.Wrap }
        Txt { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: welcome.current.body; muted: true; font.pixelSize: 15; wrapMode: Text.Wrap; lineHeight: 1.25 }
        Section {
            Layout.fillWidth: true
            Layout.topMargin: 10
            visible: !!welcome.current.features
            Repeater {
                model: welcome.current.features ?? []
                SettingRow {
                    id: feature
                    required property var modelData
                    required property int index
                    first: index === 0; symbol: modelData[0]; label: modelData[1]; subtitle: modelData[2]
                    opacity: 0
                    transform: Translate { id: rise; y: 16 }
                    SequentialAnimation {
                        running: true
                        PauseAnimation { duration: welcome.animated ? 90 + feature.index * 90 : 0 }
                        ParallelAnimation {
                            NumberAnimation { target: feature; property: "opacity"; to: 1; duration: Theme.slow; easing.type: Easing.OutCubic }
                            NumberAnimation { target: rise; property: "y"; to: 0; duration: Theme.slow; easing.type: Easing.OutCubic }
                        }
                    }
                }
            }
        }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 10
            visible: !!welcome.current.start
            spacing: 12
            AppButton { symbol: "image"; text: App.tr("Wallpapers"); onClicked: welcome.leave("kde") }
            AppButton { symbol: "font"; text: App.tr("Fonts"); onClicked: welcome.leave("google-fonts") }
            AppButton { symbol: "user"; text: App.tr("Login Screen"); onClicked: welcome.leave("gdm") }
        }
    }
    ColumnLayout {
        id: controls
        anchors { bottom: parent.bottom; bottomMargin: 32; horizontalCenter: parent.horizontalCenter }
        spacing: 18
        AppButton { id: forward; Layout.alignment: Qt.AlignHCenter; implicitWidth: 160; implicitHeight: 40; kind: "primary"; text: welcome.last ? App.tr("Get Started") : App.tr("Next"); focus: true; onClicked: welcome.next() }
        Row { Layout.alignment: Qt.AlignHCenter; spacing: 8; Repeater { model: welcome.steps.length; Rectangle { required property int index; width: index === welcome.step ? 22 : 7; height: 7; radius: 4; color: index === welcome.step ? Theme.accent : Theme.pressed; Behavior on width { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } Behavior on color { ColorAnimation { duration: Theme.normal } } } } }
    }
}
