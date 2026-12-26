# SPDX-License-Identifier: GPL-3.0-only
"""Colors and widget styles, following the author's mockup."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

TEAL_DARK = "#0b4f4a"
TEAL = "#0f766e"
ORANGE = "#f59e0b"
TEXT = "#16302e"
BACKGROUND = "#f7faf9"
MODALITY_COLORS = {"road": TEAL, "gravel": "#1a9c99", "xc": ORANGE}

STYLE = f"""
QMainWindow, QDialog, QScrollArea, #page {{ background: {BACKGROUND}; }}
QWidget {{ color: {TEXT}; font-size: 14px; }}
#navigation {{ background: white; border-bottom: 1px solid #d5e4e2; }}
#brand {{ color: {TEAL_DARK}; font-size: 20px; font-weight: bold; }}
#navigation QPushButton {{ border: none; padding: 14px 12px; background: transparent; }}
#navigation QPushButton:checked {{
    color: {TEAL}; border-bottom: 3px solid {TEAL};
}}
#navigation QPushButton:focus {{ background: #e6f2f0; }}
#title {{ color: {TEAL_DARK}; font-size: 26px; font-weight: bold; }}
#card {{ background: white; border: 1px solid #d5e4e2; border-radius: 6px; }}
#cardTitle {{ color: {TEAL_DARK}; font-size: 12px; font-weight: bold; }}
#cardValue {{ color: {TEAL_DARK}; font-size: 30px; font-weight: bold; }}
#muted {{ color: #5c7a77; font-size: 12px; }}
QProgressBar {{ border: 1px solid #d5e4e2; border-radius: 4px; background: #eef6f5; }}
QStatusBar {{ background: #eef6f5; color: #5c7a77; }}
"""


def light_palette() -> QPalette:
    """Every color the app relies on, so a dark system cannot mix with them."""
    roles = QPalette.ColorRole
    colors = {
        roles.Window: BACKGROUND,
        roles.WindowText: TEXT,
        roles.Base: "#ffffff",
        roles.AlternateBase: "#eef6f5",
        roles.Text: TEXT,
        roles.Button: "#ffffff",
        roles.ButtonText: TEXT,
        roles.ToolTipBase: "#ffffff",
        roles.ToolTipText: TEXT,
        roles.PlaceholderText: "#5c7a77",
        roles.Highlight: TEAL,
        roles.HighlightedText: "#ffffff",
    }
    palette = QPalette()
    for role, color in colors.items():
        palette.setColor(role, QColor(color))
    for role in (roles.WindowText, roles.Text, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#9bb0ae"))
    return palette


def apply_theme(application: QApplication) -> None:
    """Use the light look on every system, dark mode included."""
    # Fusion honours the palette the same way everywhere.
    application.setStyle("Fusion")
    application.setPalette(light_palette())
    application.setStyleSheet(STYLE)
