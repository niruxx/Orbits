import QtQuick
import QtQuick.Shapes

// Rounds a rectangular child without clipping masks, so it also works with software rendering.
Shape {
    id: shape
    property real radius: Theme.radiusLarge
    property color color: Theme.background
    property bool below: true
    antialiasing: true
    preferredRendererType: Shape.CurveRenderer
    ShapePath {
        strokeWidth: -1
        fillColor: shape.color
        PathSvg {
            readonly property real w: shape.width
            readonly property real h: shape.height
            readonly property bool below: shape.below
            readonly property real r: Math.min(shape.radius, w / 2, h / 2)
            path: w > 0 && h > 0 ? `M-1 -1H${r}V0A${r} ${r} 0 0 0 0 ${r}H-1Z M${w + 1} -1V${r}H${w}A${r} ${r} 0 0 0 ${w - r} 0V-1Z` + (below ? ` M${w + 1} ${h + 1}H${w - r}V${h}A${r} ${r} 0 0 0 ${w} ${h - r}H${w + 1}Z M-1 ${h + 1}V${h - r}H0A${r} ${r} 0 0 0 ${r} ${h}V${h + 1}Z` : "") : ""
        }
    }
}
