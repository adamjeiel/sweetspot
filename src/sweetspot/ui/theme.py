# SPDX-License-Identifier: GPL-3.0-only
"""The themes, each light and dark, and the widget styles built from them.

Every color of the interface comes from `now`, so read it when drawing,
never once at import time.
"""

from dataclasses import dataclass
from pathlib import Path

import matplotlib
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

MONO_FAMILIES = ["JetBrains Mono", "Cascadia Mono", "Consolas", "DejaVu Sans Mono"]
MONO = ", ".join(f'"{family}"' for family in MONO_FAMILIES) + ", monospace"

ASSETS = (Path(__file__).parent / "assets").as_posix()


@dataclass(frozen=True)
class Palette:
    """The colors of one theme. `primary` and `accent` are its two voices."""

    dark: bool
    page: str
    surface: str
    alt: str  # sidebar and status bar
    track: str  # empty cells and segmented controls
    line: str
    strong: str  # borders that must be seen, like a checkbox
    text: str
    muted: str
    soft_text: str
    disabled: str
    primary: str
    title: str
    on_primary: str
    soft: str  # tint of the primary
    soft_line: str
    accent: str
    accent_text: str
    on_accent: str
    gold_bg: str  # tint of the accent
    gold_line: str
    danger: str
    brand: str  # dark fill that always carries white content
    # For themes with a wide palette of their own; empty means shades of the two colors.
    second: str = ""  # a third voice, for gravel
    zones: tuple[str, ...] = ()  # one for each of the seven power zones


def mix(color: str, other: str, share: float) -> str:
    """`share` of the first color, the rest of the second."""
    first, second = QColor(color), QColor(other)
    return QColor(
        round(first.red() * share + second.red() * (1 - share)),
        round(first.green() * share + second.green() * (1 - share)),
        round(first.blue() * share + second.blue() * (1 - share)),
    ).name()


THEMES: dict[str, tuple[Palette, Palette]] = {
    "default": (
        Palette(
            dark=False,
            page="#fbfbf9",
            surface="#ffffff",
            alt="#f6f7f5",
            track="#f1f3f2",
            line="#e1e6e4",
            strong="#b9c6c4",
            text="#16302e",
            muted="#66777a",
            soft_text="#4b5b5e",
            disabled="#9bb0ae",
            primary="#0f766e",
            title="#0b4f4a",
            on_primary="#ffffff",
            soft="#eef6f5",
            soft_line="#cfe3e0",
            accent="#d97706",
            accent_text="#b45309",
            on_accent="#ffffff",
            gold_bg="#fdf6ea",
            gold_line="#f2d6a8",
            danger="#b42318",
            brand="#0b4f4a",
        ),
        Palette(
            dark=True,
            page="#0f1716",
            surface="#172221",
            alt="#131d1c",
            track="#1f2c2b",
            line="#2b3b39",
            strong="#4a5e5b",
            text="#e4efed",
            muted="#93a8a5",
            soft_text="#b7c7c5",
            disabled="#5d706e",
            primary="#2dd4bf",
            title="#7fe3d3",
            on_primary="#06201d",
            soft="#163532",
            soft_line="#2a5651",
            accent="#f59e0b",
            accent_text="#fbbf24",
            on_accent="#201302",
            gold_bg="#33260f",
            gold_line="#6b4d17",
            danger="#f87171",
            brand="#0b4f4a",
        ),
    ),
    "eink": (
        Palette(
            dark=False,
            page="#f3f3ef",
            surface="#fbfbf7",
            alt="#edede8",
            track="#e6e6e1",
            line="#c9c9c3",
            strong="#8f8f89",
            text="#141414",
            muted="#55554f",
            soft_text="#333330",
            disabled="#a5a59f",
            primary="#262626",
            title="#000000",
            on_primary="#fbfbf7",
            soft="#ebebe5",
            soft_line="#b9b9b3",
            accent="#5c5c58",
            accent_text="#3c3c39",
            on_accent="#ffffff",
            gold_bg="#e7e7e1",
            gold_line="#8d8d87",
            danger="#000000",
            brand="#262626",
        ),
        Palette(
            dark=True,
            page="#101010",
            surface="#191919",
            alt="#141414",
            track="#242424",
            line="#383838",
            strong="#6a6a6a",
            text="#e6e6e2",
            muted="#a3a39e",
            soft_text="#c4c4bf",
            disabled="#66665f",
            primary="#e6e6e2",
            title="#ffffff",
            on_primary="#141414",
            soft="#262626",
            soft_line="#4a4a4a",
            accent="#a8a8a2",
            accent_text="#c9c9c3",
            on_accent="#141414",
            gold_bg="#2b2b29",
            gold_line="#6a6a65",
            danger="#ffffff",
            brand="#3a3a3a",
        ),
    ),
    "gruvbox": (
        Palette(
            dark=False,
            page="#fbf1c7",
            surface="#fdf6d8",
            alt="#f2e5bc",
            track="#ebdbb2",
            line="#ddcc9f",
            strong="#bdae93",
            text="#3c3836",
            muted="#7c6f64",
            soft_text="#504945",
            disabled="#a89984",
            primary="#427b58",
            title="#2f5c41",
            on_primary="#fbf1c7",
            soft="#e8ebc3",
            soft_line="#b8c79a",
            accent="#d65d0e",
            accent_text="#af3a03",
            on_accent="#fbf1c7",
            gold_bg="#f8e3b0",
            gold_line="#e0b760",
            danger="#9d0006",
            brand="#3c5e48",
        ),
        Palette(
            dark=True,
            page="#282828",
            surface="#32302f",
            alt="#1d2021",
            track="#3c3836",
            line="#504945",
            strong="#7c6f64",
            text="#ebdbb2",
            muted="#a89984",
            soft_text="#d5c4a1",
            disabled="#7c6f64",
            primary="#8ec07c",
            title="#b8d8a8",
            on_primary="#1d2021",
            soft="#37413a",
            soft_line="#55704e",
            accent="#fe8019",
            accent_text="#fe9a47",
            on_accent="#1d2021",
            gold_bg="#46331f",
            gold_line="#7c5425",
            danger="#fb4934",
            brand="#3c5e48",
        ),
    ),
    "catppuccin": (
        Palette(
            dark=False,
            page="#e6e9ef",
            surface="#eff1f5",
            alt="#e6e9ef",
            track="#dce0e8",
            line="#ccd0da",
            strong="#acb0be",
            text="#4c4f69",
            muted="#6c6f85",
            soft_text="#5c5f77",
            disabled="#9ca0b0",
            primary="#8839ef",
            title="#8839ef",
            on_primary="#eff1f5",
            soft="#e3dbf4",
            soft_line="#cbb1f3",
            accent="#fe640b",
            accent_text="#bc4a08",
            on_accent="#ffffff",
            gold_bg="#f1e0d9",
            gold_line="#f5b997",
            danger="#d20f39",
            brand="#8839ef",
            second="#1e66f5",
            zones=(
                "#1e66f5",
                "#179299",
                "#40a02b",
                "#df8e1d",
                "#fe640b",
                "#d20f39",
                "#8839ef",
            ),
        ),
        Palette(
            dark=True,
            page="#181825",
            surface="#1e1e2e",
            alt="#11111b",
            track="#313244",
            line="#313244",
            strong="#585b70",
            text="#cdd6f4",
            muted="#a6adc8",
            soft_text="#bac2de",
            disabled="#6c7086",
            primary="#cba6f7",
            title="#cba6f7",
            on_primary="#11111b",
            soft="#36314a",
            soft_line="#60527a",
            accent="#fab387",
            accent_text="#fab387",
            on_accent="#11111b",
            gold_bg="#3d333a",
            gold_line="#765a52",
            danger="#f38ba8",
            brand="#554a6e",
            second="#89b4fa",
            zones=(
                "#89b4fa",
                "#94e2d5",
                "#a6e3a1",
                "#f9e2af",
                "#fab387",
                "#f38ba8",
                "#cba6f7",
            ),
        ),
    ),
}

now = THEMES["default"][0]


def zone_colors() -> tuple[str, ...]:
    """Five colors from easy to hard: the primary getting stronger, then the accent."""
    p = now
    shades = (mix(p.primary, p.surface, share) for share in (0.4, 0.65, 0.85))
    return (*shades, p.primary, p.accent)


def modality_color(modality: str) -> str:
    gravel = now.second or mix(now.primary, now.surface, 0.65)
    colors = {"road": now.primary, "gravel": gravel}
    return colors.get(modality, now.accent)


def style_sheet() -> str:
    """The widget styles of the current theme."""
    p = now
    check = "check-dark" if p.dark else "check"
    return f"""
QMainWindow, QDialog, QScrollArea, #page {{ background: {p.page}; }}
QWidget {{ color: {p.text}; font-size: 14px; }}
#navigation {{ background: {p.surface}; border-bottom: 1px solid {p.line}; }}
#tagline {{ color: {p.muted}; font-size: 11px; font-family: {MONO}; }}
#segmented {{ background: {p.track}; border: 1px solid {p.line}; border-radius: 9px; }}
#segmented QPushButton {{
    border: 1px solid transparent; border-radius: 7px; background: transparent;
    padding: 6px 11px; color: {p.soft_text};
}}
#segmented QPushButton:hover {{ background: {p.line}; }}
#segmented QPushButton:focus {{ border-color: {p.primary}; }}
#segmented QPushButton:checked {{
    background: {p.surface}; border-color: {p.line}; color: {p.text}; font-weight: bold;
}}
#navigation QPushButton#avatar {{ border: none; padding: 2px; background: transparent; }}
#sidebar {{ background: {p.alt}; border-right: 1px solid {p.line}; }}
#sidebarBody {{ background: {p.alt}; }}
#menu {{
    background: transparent; border: 1px solid transparent; border-radius: 7px;
    text-align: left; padding: 7px 9px; color: {p.text};
}}
#menu:hover {{ background: {p.track}; }}
#menu:focus {{ border-color: {p.primary}; }}
#menu:checked {{ background: {p.surface}; border-color: {p.line}; font-weight: bold; }}
#favorite {{ background: transparent; border: none; text-align: left; padding: 6px 4px; }}
#favorite:hover, #favorite:focus {{ background: {p.track}; }}
#chip {{
    background: {p.soft}; border: 1px solid {p.soft_line}; border-radius: 4px;
    padding: 2px 7px; font-family: {MONO}; font-size: 11px; color: {p.primary};
}}
#chipGold {{
    background: {p.gold_bg}; border: 1px solid {p.gold_line}; border-radius: 4px;
    padding: 3px 8px; font-family: {MONO}; font-size: 11px; color: {p.accent_text};
}}
#metricTitle {{ color: {p.muted}; font-size: 11px; font-family: {MONO}; }}
#heading {{ color: {p.text}; font-size: 26px; font-weight: bold; }}
#badge, #pill {{
    background: {p.soft}; border: 1px solid {p.line}; border-radius: 4px;
    padding: 2px 8px; font-family: {MONO}; font-size: 12px; color: {p.muted};
}}
#pill QLabel {{ font-family: {MONO}; font-size: 12px; color: {p.muted}; }}
#dot {{ background: {p.accent}; border-radius: 4px; }}
#kicker {{ color: {p.primary}; font-size: 11px; font-family: {MONO}; letter-spacing: 1px; }}
#title {{ color: {p.title}; font-size: 24px; font-weight: bold; }}
#section {{ color: {p.title}; font-size: 17px; font-weight: bold; }}
#rule {{ background: {p.line}; max-height: 1px; min-height: 1px; }}
#card {{ background: {p.surface}; border: 1px solid {p.line}; border-radius: 10px; }}
#cardTitle {{ color: {p.title}; font-size: 12px; font-weight: bold; }}
#cardValue {{ color: {p.title}; font-size: 28px; font-weight: bold; font-family: {MONO}; }}
#unit {{ color: {p.muted}; font-size: 13px; font-family: {MONO}; }}
#dropZone {{ background: {p.surface}; border: 2px dashed {p.soft_line}; border-radius: 8px; }}
#muted {{ color: {p.muted}; font-size: 12px; }}
#good {{ color: {p.primary}; font-size: 12px; }}
#figure {{ color: {p.title}; font-size: 13px; font-family: {MONO}; }}
QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QLineEdit {{
    background: {p.surface}; border: 1px solid {p.line}; border-radius: 6px; padding: 5px 9px;
    min-height: 20px; selection-background-color: {p.primary};
}}
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QDateEdit:focus {{ border-color: {p.primary}; }}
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
QDateEdit::drop-down {{ border: none; width: 22px; }}
QComboBox {{ padding-right: 26px; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{
    image: url("{ASSETS}/chevron-down.svg"); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{
    background: {p.surface}; border: 1px solid {p.line}; outline: none;
}}
QCheckBox::indicator {{
    width: 15px; height: 15px; border: 1px solid {p.strong}; border-radius: 4px;
    background: {p.surface};
}}
QCheckBox::indicator:checked {{
    background: {p.primary}; border-color: {p.primary}; image: url("{ASSETS}/{check}.svg");
}}
QCheckBox:focus {{ color: {p.title}; }}
#panel {{ background: {p.surface}; border: 1px solid {p.line}; border-radius: 10px; }}
#panelHead {{ border-bottom: 1px solid {p.line}; }}
#panelTitle {{ color: {p.text}; font-size: 14px; font-weight: bold; }}
#note {{ color: {p.muted}; font-size: 11px; font-family: {MONO}; }}
#section2 {{ color: {p.primary}; font-size: 11px; font-weight: bold; font-family: {MONO}; }}
#fieldName {{ color: {p.soft_text}; font-size: 12px; }}
#capsName {{ color: {p.muted}; font-size: 11px; font-family: {MONO}; }}
#tile {{ background: {p.surface}; border: 1px solid {p.line}; border-radius: 9px; }}
#tileGold {{ background: {p.gold_bg}; border: 1px solid {p.gold_line}; border-radius: 9px; }}
#tileValue {{ color: {p.text}; font-size: 20px; font-weight: bold; font-family: {MONO}; }}
#tileSmall {{ color: {p.text}; font-size: 17px; font-weight: bold; font-family: {MONO}; }}
#tileGold QLabel#metricTitle, #tileGold QLabel#tileSmall {{ color: {p.accent_text}; }}
#ftpBox {{
    font-size: 20px; font-weight: bold; color: {p.title}; border: none;
    background: transparent; padding: 0 20px 0 0;
}}
#line {{ background: {p.line}; max-height: 1px; min-height: 1px; }}
#vline {{ background: {p.line}; max-width: 1px; min-width: 1px; }}
#watts {{ color: {p.muted}; font-size: 12px; font-family: {MONO}; }}
#wattsHard {{ color: {p.accent_text}; font-size: 12px; font-weight: bold; font-family: {MONO}; }}
QPushButton {{
    background: {p.surface};
    border: 1px solid {p.line};
    border-radius: 5px;
    padding: 6px 14px;
}}
QPushButton:hover {{ border-color: {p.primary}; }}
QPushButton:focus {{ border-color: {p.primary}; background: {p.soft}; }}
QPushButton:disabled {{ color: {p.disabled}; }}
QPushButton#primary {{ background: {p.primary}; border-color: {p.primary}; color: {p.on_primary}; }}
QPushButton#primary:focus {{ border-color: {p.title}; background: {p.title}; color: {p.surface}; }}
QPushButton#accent {{ background: {p.accent}; border-color: {p.accent}; color: {p.on_accent}; }}
QPushButton#accent:hover, QPushButton#accent:focus {{ background: {p.accent_text}; }}
QPushButton#danger {{ color: {p.danger}; }}
QPushButton#thumbnail {{ padding: 2px; }}
QLabel#bubbleUser, QLabel#bubbleAi {{
    border: 1px solid {p.line}; border-radius: 10px; padding: 10px 12px; color: {p.text};
}}
QLabel#bubbleUser {{ background: {p.soft}; margin-left: 80px; }}
QLabel#bubbleAi {{ background: {p.surface}; margin-right: 40px; }}
QPushButton#star {{ color: {p.accent}; font-size: 15px; padding: 2px 9px; }}
QPushButton#primary:disabled {{
    background: {p.soft_line}; border-color: {p.soft_line}; color: {p.surface};
}}
QPlainTextEdit {{
    background: {p.surface};
    border: 1px solid {p.line};
    border-radius: 5px;
    padding: 5px;
}}
QLineEdit:focus, QPlainTextEdit:focus {{ border-color: {p.primary}; }}
QTableWidget {{
    background: {p.surface}; border: 1px solid {p.line}; alternate-background-color: {p.alt};
}}
QTableWidget::item {{ padding: 0 8px; }}
QTableWidget::item:selected {{ background: {p.soft_line}; color: {p.text}; }}
QHeaderView::section {{
    background: {p.soft}; color: {p.title}; border: none; border-bottom: 1px solid {p.line};
    padding: 7px; font-weight: bold;
}}
QPushButton#accent:hover {{ color: {p.surface}; }}
QToolTip {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.line}; }}
QProgressBar {{ border: 1px solid {p.line}; border-radius: 4px; background: {p.soft}; }}
QStatusBar {{ background: {p.alt}; color: {p.muted}; border-top: 1px solid {p.line}; }}
QStatusBar QLabel {{ font-family: {MONO}; font-size: 12px; padding: 2px 6px; }}
"""


def qt_palette() -> QPalette:
    """Every color the app relies on, so the system theme cannot mix with ours."""
    p = now
    roles = QPalette.ColorRole
    colors = {
        roles.Window: p.page,
        roles.WindowText: p.text,
        roles.Base: p.surface,
        roles.AlternateBase: p.soft,
        roles.Text: p.text,
        roles.Button: p.surface,
        roles.ButtonText: p.text,
        roles.ToolTipBase: p.surface,
        roles.ToolTipText: p.text,
        roles.PlaceholderText: p.muted,
        roles.Highlight: p.primary,
        roles.HighlightedText: p.on_primary,
        roles.Link: p.primary,
    }
    palette = QPalette()
    for role, color in colors.items():
        palette.setColor(role, QColor(color))
    for role in (roles.WindowText, roles.Text, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(p.disabled))
    return palette


def use(name: str, dark: bool) -> None:
    """Choose the theme for everything drawn from now on."""
    global now
    now = THEMES[name][int(dark)]
    matplotlib.rcParams.update(
        {
            "figure.facecolor": now.surface,
            "axes.facecolor": now.surface,
            "axes.edgecolor": now.line,
            "axes.labelcolor": now.muted,
            "axes.titlecolor": now.text,
            "text.color": now.text,
            "xtick.color": now.muted,
            "ytick.color": now.muted,
            "grid.color": now.strong,
        }
    )


def apply_theme(application: QApplication, name: str = "default", dark: bool = False) -> None:
    """Use a theme on every system, whatever the system theme is."""
    use(name, dark)
    # Fusion honours the palette the same way everywhere.
    application.setStyle("Fusion")
    application.setPalette(qt_palette())
    application.setStyleSheet(style_sheet())
