# SPDX-License-Identifier: GPL-3.0-only
"""Small line icons drawn for this project, coloured at run time."""

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

SHAPES = {
    "user": '<circle cx="12" cy="8" r="4.5"/><path d="M3.5 21c1-5 4.5-7 8.5-7s7.5 2 8.5 7"/>',
    "dashboard": '<rect x="3" y="3" width="7" height="9" rx="1"/>'
    '<rect x="14" y="3" width="7" height="5" rx="1"/>'
    '<rect x="14" y="12" width="7" height="9" rx="1"/>'
    '<rect x="3" y="16" width="7" height="5" rx="1"/>',
    "year": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "bike": '<circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/>'
    '<path d="M5.5 17l4-7h7l2 7M9.5 10l3 7 4-7M8 7h3M15 6h2l-.5 4"/>',
    "download": '<path d="M12 4v11M7 11l5 5 5-5M4 19h16"/>',
    "sidebar": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
    "notebook": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "assistant": '<path d="M4 5h16v11H10l-5 4v-4H4z"/>',
    "library": '<path d="M4 6h16M4 12h16M4 18h11"/>',
    "details": '<path d="M3 17l6-6 4 4 8-8M15 7h6v6"/>',
    "import": '<path d="M12 15V4M7 9l5-5 5 5M4 15v5h16v-5"/>',
    "settings": '<circle cx="12" cy="12" r="3.5"/>'
    '<path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>',
}
RENDER_SIZE = 48  # drawn large, so it stays sharp on high density screens


def pixmap(name: str, color: str) -> QPixmap:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round">{SHAPES[name]}</svg>'
    )
    image = QPixmap(RENDER_SIZE, RENDER_SIZE)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return image


def icon(name: str, color: str, checked_color: str) -> QIcon:
    """An icon that changes colour when its button is checked."""
    result = QIcon()
    result.addPixmap(pixmap(name, color), QIcon.Mode.Normal, QIcon.State.Off)
    result.addPixmap(pixmap(name, checked_color), QIcon.Mode.Normal, QIcon.State.On)
    return result
