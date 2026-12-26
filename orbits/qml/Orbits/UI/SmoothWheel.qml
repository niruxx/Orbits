import QtQuick

// Mouse wheel steps glide instead of jumping. Touchpads keep their own pixel-exact scrolling and momentum.
MouseArea {
    id: wheel
    required property Flickable view
    property real step: 120
    property real position
    readonly property real low: view.originY - view.topMargin
    readonly property real high: Math.max(low, view.originY + view.contentHeight + view.bottomMargin - view.height)
    parent: view.contentItem
    z: -1
    x: view.contentX
    y: view.contentY
    width: view.width
    height: view.height
    acceptedButtons: Qt.NoButton
    Behavior on position { id: glide; enabled: false; SmoothedAnimation { id: motion; duration: 260; velocity: -1 } }
    onPositionChanged: if (motion.running) view.contentY = position
    function halt() { glide.enabled = false; position = view.contentY }
    onWheel: event => {
        const turn = event.angleDelta.y
        if (event.pixelDelta.x || event.pixelDelta.y || !turn || event.modifiers !== Qt.NoModifier || Theme.normal === 0) {
            halt()
            event.accepted = false
            return
        }
        const from = motion.running ? goal : view.contentY
        const next = Math.max(low, Math.min(high, from - turn / 120 * step))
        if (Math.abs(next - view.contentY) < 0.5 && !motion.running) {
            event.accepted = false  // at the end: an outer view may scroll
            return
        }
        if (!motion.running) halt()
        view.cancelFlick()
        glide.enabled = true
        goal = next
        position = next
    }
    property real goal
    Connections { target: wheel.view; function onDraggingChanged() { if (wheel.view.dragging) wheel.halt() } }
}
