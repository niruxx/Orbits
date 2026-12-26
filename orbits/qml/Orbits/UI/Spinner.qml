import QtQuick
import QtQuick.Shapes

Item {
    id: spinner
    property int size: 28
    property color color: Theme.accentText
    implicitWidth: size
    implicitHeight: size
    Accessible.role: Accessible.ProgressBar
    Shape {
        anchors.fill: parent
        antialiasing: true
        ShapePath {
            strokeColor: spinner.color
            strokeWidth: Math.max(2, spinner.size / 11)
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            PathAngleArc {
                centerX: spinner.width / 2; centerY: spinner.height / 2
                radiusX: spinner.width / 2 - 2; radiusY: radiusX
                startAngle: 0; sweepAngle: 270
            }
        }
        RotationAnimator on rotation { from: 0; to: 360; duration: 900; loops: Animation.Infinite; running: spinner.visible }
    }
}
