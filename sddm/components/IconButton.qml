import QtQuick
import QtQuick.Layouts

Item {
    id: iconButton

    signal clicked

    property bool active: false
    readonly property bool isActive: active || focus || mouseArea.pressed || mouseArea.containsMouse
    property bool framed: false
    property string icon: ""
    property int iconSize: 24
    property color contentColor: Config.ink
    property color activeContentColor: Config.ink
    property string label: ""
    property bool showLabel: true
    property int fontSize: 20
    property color backgroundColor: Config.paper
    property color activeBackgroundColor: Config.hover
    property string tooltipText: ""
    property int preferredWidth: -1

    width: preferredWidth !== -1 ? (preferredWidth * Config.scale) : buttonContentRow.width
    height: iconSize * 2 * Config.scale

    // Framed button vs plain popup item
    PixelFrame {
        anchors.fill: parent
        visible: iconButton.framed
        fill: iconButton.isActive ? iconButton.activeBackgroundColor : iconButton.backgroundColor
        sunken: mouseArea.pressed
    }

    Rectangle {
        anchors.fill: parent
        visible: !iconButton.framed
        color: iconButton.isActive ? iconButton.activeBackgroundColor : iconButton.backgroundColor
    }

    RowLayout {
        id: buttonContentRow
        height: parent.height
        spacing: 0

        Item {
            id: iconContainer
            Layout.preferredWidth: parent.height
            Layout.preferredHeight: parent.height

            PixelIcon {
                anchors.centerIn: parent
                source: iconButton.icon
                width: iconButton.iconSize * Config.scale
                height: width
                color: iconButton.isActive ? iconButton.activeContentColor : iconButton.contentColor
                opacity: iconButton.enabled ? 1.0 : 0.5
            }
        }

        Text {
            renderType: Text.NativeRendering
            textFormat: Text.PlainText
            antialiasing: false
            Layout.alignment: Qt.AlignLeft | Qt.AlignVCenter
            Layout.fillWidth: true
            Layout.preferredWidth: iconButton.preferredWidth !== -1 ? iconButton.width - iconContainer.width : -1
            elide: Text.ElideRight
            text: iconButton.label
            visible: iconButton.showLabel && text !== ""
            font.family: Config.font
            font.pixelSize: iconButton.fontSize * Config.scale
            rightPadding: 10
            color: iconButton.isActive ? iconButton.activeContentColor : iconButton.contentColor
            opacity: iconButton.enabled ? 1.0 : 0.5
        }
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: parent.enabled
        onClicked: iconButton.clicked()
        cursorShape: Qt.PointingHandCursor

        PixelToolTip {
            parent: mouseArea
            label: iconButton.tooltipText
            visible: Config.tooltips && iconButton.tooltipText !== "" && !iconButton.active && (mouseArea.containsMouse || iconButton.focus)
        }
    }

    Keys.onPressed: function (event) {
        if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Space) {
            iconButton.clicked();
            event.accepted = true;
        }
    }
}
