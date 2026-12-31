import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

ColumnLayout {
    id: selector
    width: (320 - 24) * Config.scale

    signal layoutChanged(layoutIndex: int)
    signal close

    property int currentLayoutIndex: (keyboard && keyboard.layouts && keyboard.layouts.length > 0) ? keyboard.currentLayout : 0

    function updateLayout() {
        if (keyboard && keyboard.layouts && currentLayoutIndex >= 0 && currentLayoutIndex < keyboard.layouts.length)
            keyboard.currentLayout = currentLayoutIndex;
        selector.layoutChanged(currentLayoutIndex);
    }

    Component.onCompleted: selector.layoutChanged(currentLayoutIndex)

    Text {
        id: noLayoutMessage
        renderType: Text.NativeRendering
        textFormat: Text.PlainText
        antialiasing: false
        Layout.preferredWidth: parent.width - 5
        text: "No keyboard layout could be found. This is a known issue with Wayland."
        visible: !keyboard || !keyboard.layouts || keyboard.layouts.length === 0
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignHCenter
        color: Config.ink
        font.pixelSize: 20 * Config.scale
        font.family: Config.font
        padding: 10
    }

    ListView {
        id: layoutList
        readonly property int rowHeight: 40 * Config.scale + 5
        visible: !noLayoutMessage.visible
        Layout.preferredWidth: parent.width
        Layout.preferredHeight: Math.min((keyboard && keyboard.layouts ? keyboard.layouts.length : 0) * (rowHeight + spacing) - spacing, 300 * Config.scale)
        interactive: true
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        spacing: 2
        highlightFollowsCurrentItem: true
        highlightMoveDuration: 0
        model: keyboard && keyboard.layouts ? keyboard.layouts : []

        ScrollBar.vertical: ScrollBar {
            id: scrollbar
            policy: layoutList.contentHeight > layoutList.height ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
            contentItem: Rectangle {
                implicitWidth: 5 * Config.scale
                color: Config.ink
            }
        }

        delegate: Rectangle {
            readonly property bool selected: index === selector.currentLayoutIndex || mouseArea.containsMouse
            readonly property bool validCode: /^[a-zA-Z0-9_-]+$/.test(shortName || "")
            width: scrollbar.visible ? selector.width - 12 - scrollbar.width : selector.width
            height: layoutList.rowHeight
            color: selected ? Config.accent : "transparent"

            RowLayout {
                anchors.fill: parent
                spacing: 0

                Item {
                    Layout.preferredHeight: parent.height
                    Layout.preferredWidth: parent.height

                    Image {
                        id: flagImage
                        property bool loadFailed: false
                        anchors.centerIn: parent
                        source: (validCode && !loadFailed) ? `/usr/share/sddm/flags/${shortName}.png` : Config.getIcon("language")
                        width: 24 * Config.scale
                        height: width
                        sourceSize: Qt.size(12, 12)
                        smooth: false
                        fillMode: Image.PreserveAspectFit
                        onStatusChanged: {
                            if (status === Image.Error)
                                loadFailed = true;
                        }
                    }
                }

                Text {
                    renderType: Text.NativeRendering
                    textFormat: Text.PlainText
                    antialiasing: false
                    Layout.fillWidth: true
                    text: Languages.getLabelFor(shortName) || longName
                    color: selected ? Config.light : Config.ink
                    opacity: Languages.getLabelFor(shortName) ? 1.0 : 0.75
                    font.pixelSize: 20 * Config.scale
                    font.family: Config.font
                    elide: Text.ElideRight
                    rightPadding: 10
                }
            }

            MouseArea {
                id: mouseArea
                anchors.fill: parent
                enabled: index !== selector.currentLayoutIndex
                hoverEnabled: enabled
                cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                onClicked: {
                    selector.currentLayoutIndex = index;
                    selector.updateLayout();
                }
            }
        }
    }

    Keys.onPressed: function (event) {
        var count = (keyboard && keyboard.layouts) ? keyboard.layouts.length : 0;
        if (event.key === Qt.Key_Down && count > 0) {
            currentLayoutIndex = (currentLayoutIndex + 1) % count;
            updateLayout();
            event.accepted = true;
        } else if (event.key === Qt.Key_Up && count > 0) {
            currentLayoutIndex = (currentLayoutIndex + count - 1) % count;
            updateLayout();
            event.accepted = true;
        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Space) {
            selector.close();
            event.accepted = true;
        } else if (event.key === Qt.Key_CapsLock) {
            root.capsLockOn = !root.capsLockOn;
            event.accepted = true;
        }
    }
}
