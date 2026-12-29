# SPDX-License-Identifier: GPL-3.0-only
"""The advanced mode look: more of the theme's own two colors, never new ones."""

from PySide6.QtWidgets import QApplication

from sweetspot.ui import theme

HUES = ("primary", "accent")

_active = False


def _strong(hue: str) -> tuple[str, str, str]:
    """Text color, soft background and border of one hue."""
    p = theme.now
    if hue == "accent":
        return p.accent_text, p.gold_bg, p.gold_line
    return p.primary, p.soft, p.soft_line


def _cards() -> str:
    rules = []
    for name in HUES:
        strong, soft, border = _strong(name)
        boxes = ", ".join(f'QFrame#{kind}[hue="{name}"]' for kind in ("card", "tile", "tileGold"))
        inside = ", ".join(
            f'QFrame[hue="{name}"] QLabel#{text}'
            for text in ("cardTitle", "cardValue", "metricTitle", "tileSmall", "tileValue")
        )
        rules.append(
            f"{boxes} {{ background: {soft}; border: 1px solid {border};"
            f" border-top: 3px solid {strong}; }}\n{inside} {{ color: {strong}; }}"
        )
    return "\n".join(rules)


def _style() -> str:
    p = theme.now
    return f"""
#navigation {{ background: {p.brand}; border: none; }}
#navigation #segmented {{ background: rgba(255, 255, 255, 30); border: none; }}
#navigation #segmented QPushButton {{ color: white; }}
#navigation #segmented QPushButton:hover {{ background: rgba(255, 255, 255, 40); }}
#navigation #segmented QPushButton:checked {{ background: {p.surface}; color: {p.text}; }}
#sidebar, #sidebarBody {{ background: {p.soft}; }}
#panel, #card {{ border-color: {p.soft_line}; }}
#panelHead {{ background: {p.soft}; border-bottom: 1px solid {p.soft_line}; }}
#panelTitle {{ color: {p.title}; }}
QPushButton:checked#mode {{
    background: {p.accent}; border-color: {p.accent}; color: {p.on_accent};
}}
QStatusBar {{ background: {p.soft}; }}
{_cards()}
"""


def is_active() -> bool:
    return _active


def set_active(application: QApplication, on: bool) -> None:
    """Apply the current theme to the whole app, with or without the extra color."""
    global _active
    _active = on
    style = theme.style_sheet() + (_style() if on else "")
    if application.styleSheet() != style:  # restyling every widget is slow
        application.setPalette(theme.qt_palette())
        application.setStyleSheet(style)


def color(hue: str) -> str:
    """The color of a hue while the mode is on; otherwise always the primary."""
    if _active and hue == "accent":
        return theme.now.accent
    return theme.now.primary


def intensity_color(intensity: float) -> str:
    """Easy rides in the primary color, hard ones in the accent."""
    return color("primary" if intensity < 0.75 else "accent")


def zone_color(index: int) -> str:
    """The color of a zone, counted from zero."""
    p = theme.now
    if p.zones:
        return p.zones[min(index, len(p.zones) - 1)]
    if _active:
        ramp = (
            theme.mix(p.primary, p.surface, 0.4),
            theme.mix(p.primary, p.surface, 0.7),
            p.primary,
            theme.mix(p.primary, p.text, 0.6),
            theme.mix(p.accent, p.surface, 0.6),
            p.accent,
            theme.mix(p.accent, p.text, 0.7),
        )
        return ramp[min(index, len(ramp) - 1)]
    zones = theme.zone_colors()
    return zones[min(index, len(zones) - 1)]
