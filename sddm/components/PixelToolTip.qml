import QtQuick
import QtQuick.Controls

ToolTip {
    id: tip
    property string label: ""
    delay: 300
    leftPadding: 14
    rightPadding: 14
    topPadding: 8
    bottomPadding: 10
    y: -height - 8
    x: Math.round((parent.width - width) / 2)
    margins: 8
    contentItem: Text {
        renderType: Text.NativeRendering
        textFormat: Text.PlainText
        antialiasing: false
        text: tip.label
        font.family: Config.font
        font.pixelSize: 20 * Config.scale
        color: Config.ink
    }
    background: PixelFrame { fill: Config.light }
}
