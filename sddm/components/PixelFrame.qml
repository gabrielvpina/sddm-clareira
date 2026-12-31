import QtQuick

// Pixel art frame: stepped corners, light on top and shadow at the bottom.
Item {
    id: frame
    property int px: 4
    property color fill: Config.paper
    property color ink: Config.ink
    property color light: Qt.lighter(fill, 1.12)
    property color shade: Qt.darker(fill, 1.18)
    property bool sunken: false

    Rectangle { x: frame.px; y: 0; width: frame.width - 2 * frame.px; height: frame.height; color: frame.ink }
    Rectangle { x: 0; y: frame.px; width: frame.width; height: frame.height - 2 * frame.px; color: frame.ink }
    Rectangle { x: frame.px; y: frame.px; width: frame.width - 2 * frame.px; height: frame.height - 2 * frame.px; color: frame.fill }
    Rectangle { x: frame.px; y: frame.px; width: frame.width - 2 * frame.px; height: frame.px; color: frame.sunken ? frame.shade : frame.light }
    Rectangle { x: frame.px; y: frame.height - 2 * frame.px; width: frame.width - 2 * frame.px; height: frame.px; color: frame.shade; visible: !frame.sunken }
}
