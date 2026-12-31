import QtQuick

// Single-color icon painted at runtime (works even without graphics acceleration).
Canvas {
    id: canvas
    property string source: ""
    property color color: "#FFFFFF"
    readonly property string url: source === "" ? "" : Qt.resolvedUrl(source).toString()

    antialiasing: false
    smooth: false
    onUrlChanged: refresh()
    onColorChanged: requestPaint()
    onAvailableChanged: refresh()
    onImageLoaded: requestPaint()

    function refresh() {
        if (!available || url === "")
            return;
        if (!isImageLoaded(url))
            loadImage(url);
        requestPaint();
    }

    onPaint: {
        var ctx = getContext("2d");
        ctx.reset();
        if (url === "" || !isImageLoaded(url))
            return;
        ctx.drawImage(url, 0, 0, width, height);
        ctx.globalCompositeOperation = "source-in";
        ctx.fillStyle = color;
        ctx.fillRect(0, 0, width, height);
    }
}
