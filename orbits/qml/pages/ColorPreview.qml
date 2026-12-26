import QtQuick
import QtQuick.Layouts
import Orbits.Backend
import Orbits.UI

// A sample window painted with the draft palette, not with Orbits' own colors.
Item {
    id: preview
    property var palette_: ({})
    property bool applied: false
    readonly property color fg: palette_.window_fg ?? "#fff"
    readonly property color accent: palette_.accent ?? "#888"
    readonly property color accentInk: Theme.contrast(accent, "#000000") > Theme.contrast(accent, "#ffffff") ? "#1a1a1a" : "#ffffff"
    readonly property color dim: Theme.mix(palette_.window_bg ?? "#000", fg, 0.62)
    implicitHeight: 290
    Accessible.role: Accessible.Graphic
    Accessible.name: App.tr("Preview of the selected colors")
    Rectangle { anchors.fill: parent; radius: Theme.radiusLarge; color: preview.palette_.window_bg ?? "transparent" }
    Rectangle { width: 178; height: parent.height; color: preview.palette_.sidebar_bg ?? "transparent"
        Column { x: 10; y: 54; width: 158; spacing: 2
            Repeater { model: [["home", App.tr("Home")], ["star", App.tr("Starred")], ["download", App.tr("Downloads")], ["trash", App.tr("Trash")]]
                Rectangle { required property var modelData; required property int index; width: 158; height: 34; radius: 7; color: index === 0 ? Theme.mix(preview.palette_.sidebar_bg, preview.fg, 0.1) : "transparent"
                    Icon { x: 10; anchors.verticalCenter: parent.verticalCenter; name: parent.modelData[0]; size: 17; color: preview.fg }
                    Txt { x: 38; anchors.verticalCenter: parent.verticalCenter; text: parent.modelData[1]; color: preview.fg; font.pixelSize: 13 } } } }
    }
    Rectangle { x: 178; width: parent.width - x; height: 44; color: preview.palette_.headerbar_bg ?? "transparent"
        Txt { anchors.centerIn: parent; text: App.tr("Preview"); color: preview.fg; font.weight: Font.Bold }
    }
    Column {
        x: 198; y: 62; width: parent.width - 218; spacing: 12
        Rectangle { width: parent.width; height: 98; radius: 10; color: preview.palette_.card_bg ?? "transparent"
            Repeater { model: [[App.tr("Wi-Fi"), App.tr("Connected")], [App.tr("Bluetooth"), App.tr("Off")]]
                Item { required property var modelData; required property int index; y: index * 49; width: parent.width; height: 49
                    Column { x: 14; anchors.verticalCenter: parent.verticalCenter; Txt { text: modelData[0]; color: preview.fg; font.pixelSize: 13 } Txt { text: modelData[1]; color: preview.dim; font.pixelSize: 12 } }
                    Rectangle { anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } width: 38; height: 22; radius: 11; color: index === 0 ? preview.accent : Theme.mix(preview.palette_.card_bg, preview.fg, 0.2); Rectangle { x: index === 0 ? 19 : 3; y: 3; width: 16; height: 16; radius: 8; color: index === 0 ? preview.accentInk : preview.fg } }
                    Rectangle { visible: index === 1; width: parent.width; height: 1; color: Theme.mix(preview.palette_.card_bg, preview.fg, 0.1) } } }
        }
        Rectangle { width: parent.width; height: 34; radius: 8; color: preview.palette_.view_bg ?? "transparent"; border { width: 1; color: Theme.mix(preview.palette_.view_bg, preview.fg, 0.15) } Txt { x: 12; anchors.verticalCenter: parent.verticalCenter; text: App.tr("Search…"); color: preview.dim; font.pixelSize: 13 } }
        Row { spacing: 8
            Repeater { model: [[App.tr("Cancel"), "card_bg"], [App.tr("Save"), "accent"], [App.tr("Delete"), "destructive"]]
                Rectangle { required property var modelData; width: 84; height: 32; radius: 8; color: modelData[1] === "card_bg" ? Theme.mix(preview.palette_.window_bg, preview.fg, 0.12) : preview.palette_[modelData[1]] ?? "transparent"; Txt { anchors.centerIn: parent; text: parent.modelData[0]; font { pixelSize: 13; weight: Font.DemiBold } color: parent.modelData[1] === "accent" ? preview.accentInk : parent.modelData[1] === "destructive" ? "#ffffff" : preview.fg } } }
            Txt { height: 32; verticalAlignment: Text.AlignVCenter; leftPadding: 8; text: App.tr("Accent text"); color: preview.accent; font.pixelSize: 13 }
        }
    }
    Rectangle { anchors { right: parent.right; top: parent.top; margins: 11 } width: badge.implicitWidth + 18; height: 22; radius: 11; color: Theme.mix(preview.palette_.headerbar_bg ?? "#000", preview.fg, 0.14); Txt { id: badge; anchors.centerIn: parent; text: preview.applied ? App.tr("Applied") : App.tr("Preview only"); color: preview.fg; font.pixelSize: 11 } }
    Corners { anchors.fill: parent }
    Rectangle { anchors.fill: parent; radius: Theme.radiusLarge; color: "transparent"; border { width: 1; color: Theme.border } }
}
