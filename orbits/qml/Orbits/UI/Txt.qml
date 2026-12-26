import QtQuick

Text {
    property bool muted: false
    color: muted ? Theme.muted : Theme.text
    font.pixelSize: Theme.body
    elide: wrapMode === Text.NoWrap ? Text.ElideRight : Text.ElideNone
    textFormat: Text.PlainText
    linkColor: Theme.accentText
}
