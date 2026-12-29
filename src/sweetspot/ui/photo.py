# SPDX-License-Identifier: GPL-3.0-only
"""Reduced copies of pictures, and the round photo of the athlete."""

from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QImageReader,
    QImageWriter,
    QPainter,
    QPainterPath,
    QPixmap,
)

from sweetspot.ui import theme
from sweetspot.ui.icons import pixmap

STORED_SIZE = 256
PICTURE_SIZE = 2048  # longest side of a picture attached to a ride
FILE_FILTER = "PNG, JPEG (*.png *.jpg *.jpeg)"


def encode_photo(path: Path) -> str | None:
    """Crop the middle square, shrink it and return base64 PNG, or None if unreadable.

    Only the pixels are kept, so camera metadata such as GPS position is dropped.
    """
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)  # phones store rotation apart from the pixels
    image = reader.read()
    if image.isNull():
        return None
    side = min(image.width(), image.height())
    square = image.copy((image.width() - side) // 2, (image.height() - side) // 2, side, side)
    small = square.scaled(
        STORED_SIZE,
        STORED_SIZE,
        Qt.AspectRatioMode.IgnoreAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not QImageWriter(buffer, QByteArray(b"PNG")).write(small):
        return None
    return bytes(data.toBase64().data()).decode("ascii")


def encode_picture(path: Path) -> bytes | None:
    """A JPEG copy at most PICTURE_SIZE wide or tall, or None if unreadable.

    The pixels are painted on a new image, so camera metadata such as GPS
    position and embedded comments are left behind.
    """
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    image = reader.read()
    if image.isNull():
        return None
    if max(image.width(), image.height()) > PICTURE_SIZE:
        image = image.scaled(
            PICTURE_SIZE,
            PICTURE_SIZE,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    clean = QImage(image.size(), QImage.Format.Format_RGB888)
    clean.fill(Qt.GlobalColor.white)  # JPEG has no transparency
    painter = QPainter(clean)
    painter.drawImage(0, 0, image)
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QImageWriter(buffer, QByteArray(b"JPEG"))
    writer.setQuality(85)
    if not writer.write(clean):
        return None
    return bytes(data.data())


def avatar(photo: str, size: int, ratio: float, name: str = "") -> QPixmap:
    """A round picture of the athlete; without a photo, the initial or a silhouette."""
    pixels = round(size * ratio)
    result = QPixmap(pixels, pixels)
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    circle = QPainterPath()
    circle.addEllipse(QRectF(0, 0, pixels, pixels))
    painter.setClipPath(circle)
    image = QImage.fromData(QByteArray.fromBase64(photo.encode("ascii", "ignore")))
    if image.isNull() and name.strip():
        painter.fillRect(result.rect(), QColor(theme.now.brand))
        font = painter.font()
        font.setPixelSize(round(pixels * 0.45))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(theme.mix(theme.now.accent, "white", 0.7)))
        painter.drawText(result.rect(), Qt.AlignmentFlag.AlignCenter, name.strip()[0].upper())
    elif image.isNull():
        painter.fillRect(result.rect(), QColor(theme.now.line))
        inner = round(pixels * 0.6)
        start = (pixels - inner) // 2
        painter.drawPixmap(start, start, inner, inner, pixmap("user", theme.now.title))
    else:
        painter.drawImage(result.rect(), image)
    painter.end()
    result.setDevicePixelRatio(ratio)
    return result
