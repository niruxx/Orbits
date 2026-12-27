import QtQuick
import QtQuick.Templates as T

// A virtualized grid that keeps `itemWidth` as its column size target and fills the row.
GridView {
    id: grid
    property string name
    property real itemWidth: 196
    property real gap: 18
    property real ratio: 1.5
    property real extra: 52
    property real gutter: 20  // room for the scroll bar beside the last column
    readonly property int columns: Math.max(1, Math.floor((width - gutter + gap / 2) / itemWidth))
    readonly property real cardWidth: Math.floor(cellWidth - gap)
    readonly property real cardHeight: cardWidth / ratio + extra
    signal opened(int index)
    signal acted(int index)
    signal nearEnd
    cellWidth: Math.floor((width - gutter + gap) / columns)
    cellHeight: Math.ceil(cardHeight + gap)
    clip: true
    reuseItems: true
    cacheBuffer: Math.max(0, height)
    boundsBehavior: Flickable.StopAtBounds
    keyNavigationEnabled: true
    activeFocusOnTab: true
    Accessible.role: Accessible.List
    Accessible.name: name
    currentIndex: -1
    onActiveFocusChanged: if (activeFocus && currentIndex < 0 && count) currentIndex = 0
    Keys.onReturnPressed: event => { if (currentIndex >= 0) { if (event.modifiers & Qt.ControlModifier) acted(currentIndex); else opened(currentIndex) } }
    Keys.onSpacePressed: if (currentIndex >= 0) opened(currentIndex)
    onAtYEndChanged: if (atYEnd) nearEnd()
    onContentYChanged: if (contentHeight - contentY - height < height) nearEnd()
    onCountChanged: Qt.callLater(() => { if (contentHeight < height) nearEnd() })
    T.ScrollBar.vertical: Bar {}
    SmoothWheel { view: grid }
    add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.slow; easing.type: Easing.OutCubic } }
    removeDisplaced: Transition { NumberAnimation { properties: "x,y"; duration: Theme.slow; easing.type: Easing.OutCubic } NumberAnimation { property: "opacity"; to: 1; duration: Theme.fast; easing.type: Easing.OutCubic } }
}
