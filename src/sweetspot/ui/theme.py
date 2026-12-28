# SPDX-License-Identifier: GPL-3.0-only
"""Colors and widget styles, following the author's mockup."""

from pathlib import Path

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

TEAL_DARK = "#0b4f4a"
TEAL = "#0f766e"
ORANGE = "#d97706"
# Darker than the bar so small text stays readable on white.
ORANGE_TEXT = "#b45309"
TEXT = "#16302e"
BACKGROUND = "#fbfbf9"
# From easy to hard.
ZONE_COLORS = ("#9fd3cd", "#5bbab1", "#1a9c99", TEAL, ORANGE)
MODALITY_COLORS = {"road": TEAL, "gravel": "#1a9c99", "xc": ORANGE}

LINE = "#e1e6e4"
MUTED = "#66777a"
MONO_FAMILIES = ["JetBrains Mono", "Cascadia Mono", "Consolas", "DejaVu Sans Mono"]
MONO = ", ".join(f'"{family}"' for family in MONO_FAMILIES) + ", monospace"

ASSETS = (Path(__file__).parent / "assets").as_posix()

STYLE = f"""
QMainWindow, QDialog, QScrollArea, #page {{ background: {BACKGROUND}; }}
QWidget {{ color: {TEXT}; font-size: 14px; }}
#navigation {{ background: white; border-bottom: 1px solid {LINE}; }}
#tagline {{ color: {MUTED}; font-size: 11px; font-family: {MONO}; }}
#segmented {{ background: #f1f3f2; border: 1px solid {LINE}; border-radius: 9px; }}
#segmented QPushButton {{
    border: 1px solid transparent; border-radius: 7px; background: transparent;
    padding: 6px 14px; color: #4b5b5e;
}}
#segmented QPushButton:hover {{ background: #e8ecea; }}
#segmented QPushButton:focus {{ border-color: {TEAL}; }}
#segmented QPushButton:checked {{
    background: white; border-color: {LINE}; color: {TEXT}; font-weight: bold;
}}
#navigation QPushButton#avatar {{ border: none; padding: 2px; background: transparent; }}
#sidebar {{ background: #f6f7f5; border-right: 1px solid {LINE}; }}
#sidebarBody {{ background: #f6f7f5; }}
#favorite {{ background: transparent; border: none; text-align: left; padding: 6px 4px; }}
#favorite:hover, #favorite:focus {{ background: #e9eeec; }}
#chip {{
    background: #eef6f5; border: 1px solid #cfe3e0; border-radius: 4px;
    padding: 2px 7px; font-family: {MONO}; font-size: 11px; color: {TEAL};
}}
#chipGold {{
    background: #fdf4e7; border: 1px solid #f2d6a8; border-radius: 4px;
    padding: 3px 8px; font-family: {MONO}; font-size: 11px; color: {ORANGE_TEXT};
}}
#metricTitle {{ color: {MUTED}; font-size: 11px; font-family: {MONO}; }}
#heading {{ color: {TEXT}; font-size: 26px; font-weight: bold; }}
#badge, #pill {{
    background: #eef6f5; border: 1px solid {LINE}; border-radius: 4px;
    padding: 2px 8px; font-family: {MONO}; font-size: 12px; color: {MUTED};
}}
#pill QLabel {{ font-family: {MONO}; font-size: 12px; color: {MUTED}; }}
#dot {{ background: {ORANGE}; border-radius: 4px; }}
#kicker {{ color: {TEAL}; font-size: 11px; font-family: {MONO}; letter-spacing: 1px; }}
#title {{ color: {TEAL_DARK}; font-size: 24px; font-weight: bold; }}
#section {{ color: {TEAL_DARK}; font-size: 17px; font-weight: bold; }}
#rule {{ background: {LINE}; max-height: 1px; min-height: 1px; }}
#card {{ background: white; border: 1px solid {LINE}; border-radius: 10px; }}
#cardTitle {{ color: {TEAL_DARK}; font-size: 12px; font-weight: bold; }}
#cardValue {{ color: {TEAL_DARK}; font-size: 28px; font-weight: bold; font-family: {MONO}; }}
#unit {{ color: {MUTED}; font-size: 13px; font-family: {MONO}; }}
#dropZone {{ background: white; border: 2px dashed #9cc9c4; border-radius: 8px; }}
#muted {{ color: {MUTED}; font-size: 12px; }}
#good {{ color: {TEAL}; font-size: 12px; }}
#figure {{ color: {TEAL_DARK}; font-size: 13px; font-family: {MONO}; }}
QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QLineEdit {{
    background: white; border: 1px solid {LINE}; border-radius: 6px; padding: 5px 9px;
    min-height: 20px; selection-background-color: {TEAL};
}}
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {{ border-color: {TEAL}; }}
QSpinBox, QDoubleSpinBox, QDateEdit {{ padding-right: 22px; font-family: {MONO}; }}
QSpinBox::up-button, QDoubleSpinBox::up-button, QDateEdit::up-button {{
    subcontrol-origin: border; subcontrol-position: top right; width: 20px; border: none;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button, QDateEdit::down-button {{
    subcontrol-origin: border; subcontrol-position: bottom right; width: 20px; border: none;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow, QDateEdit::up-arrow {{
    image: url("{ASSETS}/chevron-up.svg"); width: 10px; height: 10px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QDateEdit::down-arrow {{
    image: url("{ASSETS}/chevron-down.svg"); width: 10px; height: 10px;
}}
QComboBox {{ padding-right: 26px; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: url("{ASSETS}/chevron-down.svg"); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{ background: white; border: 1px solid {LINE}; outline: none; }}
QCheckBox::indicator {{
    width: 15px; height: 15px; border: 1px solid #b9c6c4; border-radius: 4px; background: white;
}}
QCheckBox::indicator:checked {{
    background: {TEAL}; border-color: {TEAL}; image: url("{ASSETS}/check.svg");
}}
QCheckBox:focus {{ color: {TEAL_DARK}; }}
#panel {{ background: white; border: 1px solid {LINE}; border-radius: 10px; }}
#panelHead {{ border-bottom: 1px solid {LINE}; }}
#panelTitle {{ color: {TEXT}; font-size: 14px; font-weight: bold; }}
#note {{ color: {MUTED}; font-size: 11px; font-family: {MONO}; }}
#section2 {{ color: {TEAL}; font-size: 11px; font-weight: bold; font-family: {MONO}; }}
#fieldName {{ color: #4b5b5e; font-size: 12px; }}
#capsName {{ color: {MUTED}; font-size: 11px; font-family: {MONO}; }}
#tile {{ background: white; border: 1px solid {LINE}; border-radius: 9px; }}
#tileGold {{ background: #fdf6ea; border: 1px solid #f2d6a8; border-radius: 9px; }}
#tileValue {{ color: {TEXT}; font-size: 20px; font-weight: bold; font-family: {MONO}; }}
#tileSmall {{ color: {TEXT}; font-size: 17px; font-weight: bold; font-family: {MONO}; }}
#tileGold QLabel#metricTitle, #tileGold QLabel#tileSmall {{ color: {ORANGE_TEXT}; }}
#ftpBox {{
    font-size: 20px; font-weight: bold; color: {TEAL_DARK}; border: none;
    background: transparent; padding: 0 20px 0 0;
}}
#line {{ background: {LINE}; max-height: 1px; min-height: 1px; }}
#vline {{ background: {LINE}; max-width: 1px; min-width: 1px; }}
#watts {{ color: {MUTED}; font-size: 12px; font-family: {MONO}; }}
#wattsHard {{ color: {ORANGE_TEXT}; font-size: 12px; font-weight: bold; font-family: {MONO}; }}
QPushButton {{
    background: white;
    border: 1px solid {LINE};
    border-radius: 5px;
    padding: 6px 14px;
}}
QPushButton:hover {{ border-color: {TEAL}; }}
QPushButton:focus {{ border-color: {TEAL}; background: #eef6f5; }}
QPushButton:disabled {{ color: #9bb0ae; }}
QPushButton#primary {{ background: {TEAL}; border-color: {TEAL}; color: white; }}
QPushButton#primary:focus {{ border-color: {TEAL_DARK}; background: {TEAL_DARK}; }}
QPushButton#accent {{ background: {ORANGE}; border-color: {ORANGE}; color: white; }}
QPushButton#accent:hover, QPushButton#accent:focus {{ background: {ORANGE_TEXT}; }}
QPushButton#danger {{ color: #b42318; }}
QPushButton#star {{ color: {ORANGE}; font-size: 15px; padding: 2px 9px; }}
QPushButton#primary:disabled {{ background: #b7d3d0; border-color: #b7d3d0; color: white; }}
QPlainTextEdit {{
    background: white;
    border: 1px solid {LINE};
    border-radius: 5px;
    padding: 5px;
}}
QLineEdit:focus, QPlainTextEdit:focus {{ border-color: {TEAL}; }}
QTableWidget {{ background: white; border: 1px solid {LINE}; alternate-background-color: #f4f9f8; }}
QTableWidget::item {{ padding: 0 8px; }}
QTableWidget::item:selected {{ background: #cfe8e5; color: {TEXT}; }}
QHeaderView::section {{
    background: #eef6f5; color: {TEAL_DARK}; border: none; border-bottom: 1px solid {LINE};
    padding: 7px; font-weight: bold;
}}
QProgressBar {{ border: 1px solid {LINE}; border-radius: 4px; background: #eef6f5; }}
QStatusBar {{ background: #f6f7f5; color: {MUTED}; border-top: 1px solid {LINE}; }}
QStatusBar QLabel {{ font-family: {MONO}; font-size: 12px; padding: 2px 6px; }}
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
