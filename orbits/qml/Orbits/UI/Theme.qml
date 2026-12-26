pragma Singleton
import QtQuick
import Orbits.Backend

// Design tokens. Every color, size and duration in the interface comes from here.
QtObject {
    id: theme

    readonly property SystemPalette system: SystemPalette {}
    readonly property bool systemDark: Qt.styleHints.colorScheme === Qt.ColorScheme.Unknown ? luminance(system.window) < 0.4 : Qt.styleHints.colorScheme === Qt.ColorScheme.Dark
    onSystemDarkChanged: App.setSystemDark(systemDark)
    Component.onCompleted: App.setSystemDark(systemDark)

    readonly property bool dark: App.appearance.color_scheme === "dark" || (App.appearance.color_scheme !== "light" && systemDark)
    // The desktop's own surfaces are only used in its own light or dark style.
    readonly property bool useSystem: App.appearance.surface_mode === "system" && dark === systemDark

    readonly property color background: useSystem ? system.window : dark ? "#18191f" : "#f7f7fa"
    readonly property color sidebar: useSystem ? mix(system.window, system.windowText, 0.035) : dark ? "#202127" : "#eeeef3"
    readonly property color surface: useSystem ? (dark ? mix(system.window, system.windowText, 0.08) : system.base) : dark ? "#2b2c34" : "#ffffff"
    readonly property color text: useSystem ? system.windowText : dark ? "#eeeff4" : "#1c1d24"
    readonly property color muted: mix(background, text, dark ? 0.64 : 0.68)
    readonly property color faint: mix(background, text, dark ? 0.44 : 0.50)
    readonly property color field: mix(background, text, dark ? 0.035 : 0.0)
    readonly property color border: mix(background, text, dark ? 0.15 : 0.16)
    readonly property color divider: mix(background, text, dark ? 0.085 : 0.10)
    readonly property color hover: mix(background, text, dark ? 0.10 : 0.07)
    readonly property color pressed: mix(background, text, dark ? 0.16 : 0.12)
    readonly property color popup: useSystem ? surface : dark ? "#26272f" : "#ffffff"
    readonly property color scrim: Qt.rgba(0, 0, 0, dark ? 0.55 : 0.35)

    readonly property color accent: {
        if (App.appearance.accent_mode === "custom")
            return App.appearance.accent_custom
        if (App.appearance.accent_mode === "system")
            return App.desktopAccent !== "" ? App.desktopAccent : system.accent
        return dark ? "#c3b0f5" : "#7a5fd0"
    }
    readonly property color accentInk: contrast(accent, "#17181d") >= contrast(accent, "#ffffff") ? "#17181d" : "#ffffff"
    // The accent as text or icon color: adjusted until it is readable on the background.
    readonly property color accentText: readable(accent, background, 4.5)
    readonly property color selection: mix(sidebar, accent, dark ? 0.20 : 0.16)
    readonly property color danger: readable(dark ? "#f0808c" : "#c02b3c", background, 4.5)
    readonly property color dangerFill: dark ? "#c8485a" : "#c02b3c"
    readonly property color warning: readable(dark ? "#e8b765" : "#8a5a00", background, 4.5)
    readonly property color success: readable(dark ? "#86cf9c" : "#1f7a3d", background, 4.5)

    readonly property int radiusSmall: 6
    readonly property int radius: 8
    readonly property int radiusLarge: 12
    readonly property int control: 36
    readonly property int icon: 20
    readonly property int gap: 8
    readonly property int margin: 28
    readonly property int sidebarWidth: 264
    readonly property int fast: App.appearance.reduce_motion ? 0 : 150
    readonly property int normal: App.appearance.reduce_motion ? 0 : 260
    readonly property int slow: App.appearance.reduce_motion ? 0 : 380
    readonly property int sidebarRail: 64
    // Height of the row with the window buttons in narrow windows, where pages start below it.
    readonly property int titleBar: 48
    // Distance from the top of the window to a page's first line. The window buttons share that line.
    readonly property int pageTop: 14
    // Space the window buttons take from the right edge; the main window sets both.
    property real controlsWidth: 0
    property real controlsInset: 0
    // Corner radius of the window; the main window sets it to 0 when maximized or decorated by the desktop.
    property real windowRadius: 0

    readonly property int small: 12
    readonly property int body: 14
    readonly property int heading: 16
    readonly property int title: 24

    function luminance(c) {
        const f = v => v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)
        return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b)
    }
    function asColor(c) { return Qt.darker(c, 1.0) }
    function contrast(a, b) {
        const x = luminance(asColor(a)), y = luminance(asColor(b))
        return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
    }
    function mix(a, b, t) {
        a = asColor(a); b = asColor(b)
        return Qt.rgba(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, 1)
    }
    function readable(c, over, ratio) {
        const goal = luminance(asColor(over)) < 0.4 ? "#ffffff" : "#000000"
        for (let t = 0; t <= 1; t += 0.05)
            if (contrast(mix(c, goal, t), over) >= ratio)
                return mix(c, goal, t)
        return goal
    }
    // The invisible version of a color. Fading from "transparent" would pass through gray, because that is invisible black.
    function clear(c) { c = asColor(c); return Qt.rgba(c.r, c.g, c.b, 0) }
    function hex(c) { return asColor(c).toString().slice(-6) }
}
