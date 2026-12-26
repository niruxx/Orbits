import QtQuick

// Resize handles for a window without system decorations.
Item {
    id: edges
    required property Window window
    property int grip: 4
    anchors.fill: parent
    Repeater {
        model: [{e: Qt.TopEdge, c: Qt.SizeVerCursor}, {e: Qt.BottomEdge, c: Qt.SizeVerCursor}, {e: Qt.LeftEdge, c: Qt.SizeHorCursor}, {e: Qt.RightEdge, c: Qt.SizeHorCursor},
                {e: Qt.TopEdge | Qt.LeftEdge, c: Qt.SizeFDiagCursor}, {e: Qt.BottomEdge | Qt.RightEdge, c: Qt.SizeFDiagCursor},
                {e: Qt.TopEdge | Qt.RightEdge, c: Qt.SizeBDiagCursor}, {e: Qt.BottomEdge | Qt.LeftEdge, c: Qt.SizeBDiagCursor}]
        MouseArea {
            required property var modelData
            readonly property int e: modelData.e
            readonly property bool corner: (e & (Qt.LeftEdge | Qt.RightEdge)) && (e & (Qt.TopEdge | Qt.BottomEdge))
            readonly property int size: corner ? edges.grip * 2 : edges.grip
            width: e & (Qt.LeftEdge | Qt.RightEdge) ? size : edges.width
            height: e & (Qt.TopEdge | Qt.BottomEdge) ? size : edges.height
            x: e & Qt.RightEdge ? edges.width - width : 0
            y: e & Qt.BottomEdge ? edges.height - height : 0
            cursorShape: modelData.c
            onPressed: edges.window.startSystemResize(e)
        }
    }
}
