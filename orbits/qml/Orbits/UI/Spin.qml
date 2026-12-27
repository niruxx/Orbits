import QtQuick
import QtQuick.Templates as T
import Orbits.Backend

// Works in real units; Qt's SpinBox only knows integers.
T.SpinBox {
    id: control
    property string name
    property real minimum: 0
    property real maximum: 100
    property real step: 1
    property int decimals: 0
    property string unit
    property real number: 0
    signal picked(real number)
    readonly property real factor: Math.pow(10, decimals)
    from: Math.round(minimum * factor)
    to: Math.round(maximum * factor)
    stepSize: Math.max(1, Math.round(step * factor))
    value: Math.round(number * factor)
    onValueModified: { const v = value / factor; value = Qt.binding(() => Math.round(number * factor)); picked(v) }
    editable: true
    implicitWidth: 140
    implicitHeight: Theme.control
    leftPadding: 34
    rightPadding: 34
    opacity: enabled ? 1 : 0.5
    Accessible.name: name
    textFromValue: (v, locale) => Number(v / factor).toLocaleString(locale, "f", decimals) + (unit ? " " + unit : "")
    valueFromText: (t, locale) => { try { return Math.round(Number.fromLocaleString(locale, t.replace(unit, "").trim()) * factor) } catch (e) { return value } }
    contentItem: TextInput {
        text: control.displayText
        Accessible.name: control.name
        color: Theme.text
        font.pixelSize: Theme.body
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        selectByMouse: true
        selectionColor: Theme.accent
        selectedTextColor: Theme.accentInk
        inputMethodHints: Qt.ImhFormattedNumbersOnly
    }
    down.indicator: SpinPart { symbol: "minus"; x: 1; hot: control.down.hovered; held: control.down.pressed; enabled: control.value > control.from }
    up.indicator: SpinPart { symbol: "plus"; x: control.width - width - 1; hot: control.up.hovered; held: control.up.pressed; enabled: control.value < control.to }
    background: Rectangle { radius: Theme.radius; color: Theme.field; border { width: control.activeFocus ? 2 : 1; color: control.activeFocus ? Theme.accent : Theme.border } }
}
