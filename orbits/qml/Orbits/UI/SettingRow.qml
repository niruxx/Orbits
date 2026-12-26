import QtQuick
import QtQuick.Layouts

// One settings row: text on the left, a control on the right (below it when narrow).
Item {
    id: row
    property string label
    property string subtitle
    property string symbol
    property bool first: false
    default property alias control: slot.data
    property alias leading: lead.data
    readonly property bool narrow: width < 460 && slot.implicitWidth > width * 0.45
    Layout.fillWidth: true
    implicitHeight: narrow ? textColumn.implicitHeight + slot.implicitHeight + 32 : Math.max(48, textColumn.implicitHeight + 18, slot.implicitHeight + 14)
    Rectangle { visible: !row.first; x: 16; width: parent.width - 32; height: 1; color: Theme.divider }
    RowLayout { id: lead; x: 16; height: row.narrow ? textColumn.implicitHeight + 20 : row.height; spacing: 12
        Icon { visible: row.symbol !== ""; name: row.symbol; size: 18; color: Theme.muted }
    }
    Column {
        id: textColumn
        spacing: 2
        x: 16 + (lead.implicitWidth > 0 ? lead.implicitWidth + 12 : 0)
        y: row.narrow ? 11 : (row.height - height) / 2
        width: (row.narrow ? row.width - 16 : row.width - slot.width - 32) - x
        Txt { width: parent.width; text: row.label; visible: text !== ""; font.weight: Font.Medium; wrapMode: Text.Wrap }
        Txt { width: parent.width; text: row.subtitle; visible: text !== ""; muted: true; font.pixelSize: 13; wrapMode: Text.Wrap }
    }
    RowLayout {
        id: slot
        spacing: 8
        width: Math.min(implicitWidth, row.width - 32)
        x: row.narrow ? 16 : row.width - width - 16
        y: row.narrow ? textColumn.y + textColumn.height + 8 : (row.height - height) / 2
    }
}
