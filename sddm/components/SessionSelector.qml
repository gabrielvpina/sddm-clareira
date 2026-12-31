import QtQuick
import QtQuick.Layouts
import QtQuick.Controls

ColumnLayout {
    id: selector
    width: (424 - 24) * Config.scale

    signal sessionChanged(sessionIndex: int, iconPath: string, label: string)
    signal close

    property int currentSessionIndex: (sessionModel && sessionModel.lastIndex >= 0) ? sessionModel.lastIndex : 0

    function getSessionIcon(name) {
        var lower = name ? name.toLowerCase() : "";
        for (var icon of ["hyprland", "xfce"]) {
            if (lower.includes(icon))
                return "../icons/sessions/" + icon + ".svg";
        }
        return "../icons/sessions/default.svg";
    }

    ListView {
        id: sessionList
        readonly property int rowHeight: 40 * Config.scale
        Layout.preferredWidth: parent.width
        Layout.preferredHeight: Math.min((sessionModel ? sessionModel.rowCount() : 0) * (rowHeight + spacing), 300 * Config.scale)
        interactive: true
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        spacing: 2
        highlightFollowsCurrentItem: true
        highlightMoveDuration: 0
        model: sessionModel
        currentIndex: selector.currentSessionIndex

        ScrollBar.vertical: ScrollBar {
            id: scrollbar
            policy: sessionList.contentHeight > sessionList.height ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
            contentItem: Rectangle {
                implicitWidth: 5 * Config.scale
                color: Config.ink
            }
        }

        onCurrentIndexChanged: {
            var sessionName = sessionModel.data(sessionModel.index(currentIndex, 0), 260);
            selector.currentSessionIndex = currentIndex;
            selector.sessionChanged(currentIndex, getSessionIcon(sessionName), sessionName);
        }

        delegate: Rectangle {
            readonly property bool selected: index === selector.currentSessionIndex || itemMouseArea.containsMouse
            width: scrollbar.visible ? sessionList.width - 12 - scrollbar.width : sessionList.width
            height: sessionList.rowHeight
            color: selected ? Config.accent : "transparent"

            RowLayout {
                anchors.fill: parent
                Item {
                    Layout.preferredWidth: parent.height
                    Layout.preferredHeight: parent.height
                    PixelIcon {
                        anchors.centerIn: parent
                        source: selector.getSessionIcon(name)
                        width: 24 * Config.scale
                        height: width
                        color: selected ? Config.light : Config.ink
                    }
                }
                Text {
                    renderType: Text.NativeRendering
                    textFormat: Text.PlainText
                    antialiasing: false
                    Layout.fillWidth: true
                    rightPadding: 6
                    elide: Text.ElideRight
                    text: name
                    color: selected ? Config.light : Config.ink
                    font.pixelSize: 20 * Config.scale
                    font.family: Config.font
                }
            }

            MouseArea {
                id: itemMouseArea
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                hoverEnabled: true
                onClicked: sessionList.currentIndex = index
            }
        }
    }

    Keys.onPressed: function (event) {
        var count = sessionModel ? sessionModel.rowCount() : 0;
        if (event.key === Qt.Key_Down && count > 0) {
            sessionList.currentIndex = (sessionList.currentIndex + 1) % count;
            event.accepted = true;
        } else if (event.key === Qt.Key_Up && count > 0) {
            sessionList.currentIndex = (sessionList.currentIndex + count - 1) % count;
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
