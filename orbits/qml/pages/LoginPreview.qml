import QtQuick
import QtQuick.Effects
import Orbits.Backend
import Orbits.UI

// A scaled sketch of the login screen drawn from the editor's current values.
Item {
    id: preview
    property var login
    property string mode: "login"
    readonly property var v: login.values
    readonly property string manager: login.manager
    readonly property bool lock: manager === "gdm" && mode === "lock"
    readonly property real unit: width / 1920
    readonly property var layout_: v.bg_monitors ?? []
    readonly property real aspect: {
        if (!layout_.length || lock) return 16 / 9
        const w = Math.max(...layout_.map(m => m.x + m.width)) - Math.min(...layout_.map(m => m.x))
        const h = Math.max(...layout_.map(m => m.y + m.height)) - Math.min(...layout_.map(m => m.y))
        return w > 0 && h > 0 ? w / h : 16 / 9
    }
    readonly property bool image: v.bg_mode === "image" || (v.bg_mode === "default" && login.previewImage !== "")
    readonly property color ink: (manager === "gdm" && v.text_color) || "#f6f6f4"
    readonly property color tint: {
        if (manager === "gdm") { const a = accentRow?.choices?.find(c => c.value === v.accent_color); return a ? a.color : "#3584e4" }
        return manager === "plasmalogin" && v.sync_appearance && v.accent ? v.accent : "#3daee9"
    }
    readonly property var accentRow: { for (const t of login.tabs) for (const s of t.sections) for (const r of s.rows) if (r.key === "accent_color") return r; return null }
    readonly property font face: App.parseFont((manager === "gdm" ? v.font_name : v.font) || "Sans 11")
    readonly property bool usersHidden: manager === "gdm" && !!v.disable_user_list
    readonly property bool avatar: manager !== "sddm" || v.avatars !== false
    readonly property bool sketch: manager !== "sddm" || login.screenshot === "" || (v.bg_mode ?? "default") !== "default"
    property date now: new Date()
    Timer { interval: 1000; repeat: true; running: preview.visible; onTriggered: preview.now = new Date() }
    implicitHeight: width / aspect
    clip: true
    Accessible.role: Accessible.Graphic
    Accessible.name: App.tr("Login screen preview")

    component Label: Txt { font.family: preview.face.family; color: preview.ink }

    Rectangle {
        id: backdrop
        anchors.fill: parent
        color: preview.v.bg_mode === "color" && !preview.lock ? preview.v.bg_color : preview.manager === "gdm" ? "#222226" : "#1b2230"
    }
    Rectangle {
        anchors.fill: parent
        visible: preview.v.bg_mode === "gradient" && !preview.lock
        gradient: Gradient { orientation: preview.v.bg_gradient === "horizontal" ? Gradient.Horizontal : Gradient.Vertical; GradientStop { position: 0; color: preview.v.bg_color ?? "#000" } GradientStop { position: 1; color: preview.v.bg_color2 ?? "#000" } }
    }
    Item {
        id: picture
        anchors.fill: parent
        visible: preview.lock || preview.image || !preview.sketch
        Thumb { anchors.fill: parent; rounded: false; decode: 1920; source: preview.lock ? App.lockPage.image : preview.image ? preview.login.previewImage : preview.login.screenshot }
        layer.enabled: GraphicsInfo.api !== GraphicsInfo.Software && blur > 0
        readonly property real blur: preview.lock ? 60 : preview.v.bg_mode === "image" ? Number(preview.v.bg_blur ?? 0) : 0
        layer.effect: MultiEffect { blurEnabled: true; blurMax: 64; blur: Math.min(1, picture.blur * preview.unit / 24); autoPaddingEnabled: false }
    }
    Rectangle { anchors.fill: parent; color: "#000000"; opacity: preview.lock ? 0.35 : preview.v.bg_mode === "image" ? Number(preview.v.bg_dim ?? 0) / 100 : 0 }

    // GNOME top bar
    Rectangle {
        visible: preview.manager === "gdm"
        width: parent.width
        height: Math.max(16, 34 * preview.unit)
        color: preview.v.panel_custom ? Qt.rgba(0, 0, 0, Number(preview.v.panel_opacity) / 100) : "transparent"
        Label { anchors.centerIn: parent; color: "#ffffff"; font { pixelSize: Math.max(8, 15 * preview.unit); weight: Font.Bold } text: preview.barClock() }
        Row { anchors { right: parent.right; rightMargin: 12 * preview.unit + 4; verticalCenter: parent.verticalCenter } spacing: 5
            Repeater { model: ["wifi", "sound", "power"]; Icon { required property string modelData; name: modelData; size: Math.max(9, 18 * preview.unit); color: "#ffffff" } }
            Label { visible: !!preview.v.show_battery_percentage; color: "#ffffff"; text: "80%"; font.pixelSize: Math.max(8, 14 * preview.unit) } }
    }
    function barClock() {
        const h12 = v.clock_format === "12h"
        return (v.clock_show_weekday ? Qt.formatDate(now, "ddd ") : "") + (v.clock_show_date !== false ? Qt.formatDate(now, "MMM d  ") : "") + Qt.formatTime(now, (h12 ? "h:mm" : "HH:mm") + (v.clock_show_seconds ? ":ss" : "") + (h12 ? " AP" : ""))
    }

    // Clock of the GNOME lock screen, Plasma and most SDDM themes
    Column {
        visible: preview.lock || (preview.manager === "plasmalogin" && preview.v.show_clock !== false)
        anchors.horizontalCenter: parent.horizontalCenter
        y: preview.height * (preview.lock ? 0.33 : 0.13)
        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.formatTime(preview.now, preview.v.clock_format === "12h" ? "h:mm" : "HH:mm")
            font { pixelSize: Math.max(12, (preview.lock ? Number(preview.v.clock_size) * 14.67 : 90) * preview.unit); weight: preview.lock ? Number(preview.v.clock_weight) : Font.Light; family: preview.lock && preview.v.clock_font ? preview.v.clock_font : preview.face.family }
        }
        Label { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatDate(preview.now, "dddd, MMMM d"); font.pixelSize: Math.max(8, 27 * preview.unit) }
    }
    Rectangle { visible: preview.lock; anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 50 * preview.unit } width: hint.implicitWidth + 24; height: hint.implicitHeight + 10; radius: height / 2; color: "#30ffffff"; Label { id: hint; anchors.centerIn: parent; text: App.tr("Click or press a key to unlock"); font.pixelSize: Math.max(8, 16 * preview.unit) } }

    // User and password
    Column {
        visible: !preview.lock && preview.sketch
        anchors.centerIn: parent
        anchors.verticalCenterOffset: preview.manager === "gdm" ? 0 : preview.height * 0.1
        spacing: 14 * preview.unit
        Label { visible: preview.manager === "gdm" && !!preview.v.banner_enable && !!preview.v.banner_text; anchors.horizontalCenter: parent.horizontalCenter; width: Math.min(implicitWidth, preview.width * 0.6); horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: preview.v.banner_text ?? ""; font.pixelSize: Math.max(8, 19 * preview.unit) }
        Rectangle { visible: !preview.usersHidden && preview.avatar; anchors.horizontalCenter: parent.horizontalCenter; width: Math.max(38, 130 * preview.unit); height: width; radius: width / 2; color: Qt.rgba(1, 1, 1, 0.16); border { width: 1; color: Qt.rgba(1, 1, 1, 0.25) } Label { anchors.centerIn: parent; text: preview.login.user.name.slice(0, 1).toUpperCase(); font { pixelSize: parent.width * 0.42; weight: Font.DemiBold } } }
        Label { visible: !preview.usersHidden; anchors.horizontalCenter: parent.horizontalCenter; text: preview.login.user.name; font { pixelSize: Math.max(10, 28 * preview.unit); weight: Font.DemiBold } }
        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; width: Math.max(130, 340 * preview.unit); height: Math.max(20, 46 * preview.unit); radius: preview.manager === "gdm" ? height / 3 : 4; color: "#40000000"; border { width: Math.max(1.5, 3 * preview.unit); color: preview.tint } Label { x: 10; anchors.verticalCenter: parent.verticalCenter; opacity: 0.75; text: preview.usersHidden ? App.tr("Username") : App.tr("Password"); font.pixelSize: Math.max(8, 17 * preview.unit) } }
        Label { visible: preview.manager === "gdm" && !preview.usersHidden; anchors.horizontalCenter: parent.horizontalCenter; opacity: 0.8; text: App.tr("Not listed?"); font.pixelSize: Math.max(8, 16 * preview.unit) }
        Row { visible: preview.manager !== "gdm"; anchors.horizontalCenter: parent.horizontalCenter; topPadding: 50 * preview.unit; spacing: 40 * preview.unit; Repeater { model: ["moon", "refresh", "power"]; Icon { required property string modelData; name: modelData; size: Math.max(12, 32 * preview.unit); color: preview.ink } } }
    }
    Thumb { visible: preview.manager === "gdm" && !preview.lock && !!preview.v.logo; anchors { bottom: parent.bottom; bottomMargin: 34 * preview.unit; horizontalCenter: parent.horizontalCenter } width: 300 * preview.unit; height: 74 * preview.unit; rounded: false; fillMode: Image.PreserveAspectFit; decode: 512; source: visible ? "local:" + preview.v.logo : ""; opacity: status === "ready" ? 1 : 0 }
    Corners { anchors.fill: parent }
    Rectangle { anchors.fill: parent; radius: Theme.radiusLarge; color: "transparent"; border { width: 1; color: Theme.border } }
}
