import QtQuick

Item {
    id: avatar
    property string source: ""
    property bool active: false
    property string tooltipText: ""
    property bool showTooltip: false
    property bool loadFailed: false
    readonly property int px: 4
    // SDDM's generic icon or any remote URL is replaced by the theme's avatar
    readonly property bool generic: source === "" || source.indexOf("/sddm/faces/.face.icon") !== -1 || /^[a-z][a-z0-9+.-]*:/i.test(source) && !/^file:/i.test(source)

    signal clicked

    onSourceChanged: loadFailed = false

    PixelFrame { anchors.fill: parent }

    Image {
        anchors.fill: parent
        anchors.margins: avatar.px
        source: (avatar.generic || avatar.loadFailed) ? Config.getIcon("avatar-default.png") : avatar.source
        // Photo shrunk and enlarged without smoothing = automatic pixel art
        sourceSize: (avatar.generic || avatar.loadFailed) ? undefined : Qt.size(40, 40)
        smooth: false
        mipmap: false
        fillMode: Image.PreserveAspectCrop
        onStatusChanged: {
            if (status === Image.Error)
                avatar.loadFailed = true;
        }
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: avatar.clicked()

        PixelToolTip {
            parent: mouseArea
            label: avatar.tooltipText
            visible: Config.tooltips && avatar.tooltipText !== "" && (avatar.showTooltip || mouseArea.containsMouse)
        }
    }
}
