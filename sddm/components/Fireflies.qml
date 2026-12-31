import QtQuick

// Specks of light floating among the trees, on the same grid as the wallpaper.
Item {
    id: motes
    Repeater {
        model: Config.animations ? 14 : 0
        Rectangle {
            property real baseX: Math.random() * motes.width
            property real baseY: motes.height * (0.12 + Math.random() * 0.5)
            property real t: 0
            property real phase: Math.random() * 6.28
            x: Math.round((baseX + Math.sin(t + phase) * 60) / 4) * 4
            y: Math.round((baseY + Math.cos(t * 2 + phase) * 28) / 4) * 4
            width: 4
            height: 4
            color: Config.light
            opacity: Math.round((0.5 + 0.5 * Math.sin(t * 3 + phase)) * 4) / 5
            NumberAnimation on t {
                from: 0
                to: 6.2832
                duration: 16000 + Math.random() * 12000
                loops: Animation.Infinite
            }
        }
    }
}
