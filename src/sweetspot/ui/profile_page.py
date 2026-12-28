# SPDX-License-Identifier: GPL-3.0-only
"""The athlete: photo, body, FTP, training zones and dashboard metrics."""

from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
)

from sweetspot.core.zones import POWER_ZONE_LIMITS, ZONE_LIMITS, valid_limits
from sweetspot.i18n.translator import tr
from sweetspot.services.settings import (
    FTP_W_RANGE,
    HEIGHT_CM_RANGE,
    MAX_HEART_RATE_RANGE,
    WEIGHT_KG_RANGE,
    Settings,
    save_settings,
)
from sweetspot.ui import dialogs
from sweetspot.ui.dashboard_page import METRICS
from sweetspot.ui.formatting import number
from sweetspot.ui.kit import (
    NumberBox,
    Panel,
    Pill,
    Switch,
    Tile,
    button,
    field,
    line_label,
    separator,
)
from sweetspot.ui.periods import STATS, Page, zone_range
from sweetspot.ui.photo import avatar, encode_photo
from sweetspot.ui.widgets import label


def _optional(box: QSpinBox | QDoubleSpinBox, low: int, high: int, empty: str) -> None:
    """The value just below the range stands for 'no value'."""
    box.setRange(low - 1, high)
    box.setSpecialValueText(tr(empty))


def _value(box: QSpinBox) -> int:
    return 0 if box.value() == box.minimum() else box.value()


def _limit_boxes(count: int, highest: int, title: str) -> list[QSpinBox]:
    boxes = [QSpinBox() for _ in range(count)]
    for zone, box in enumerate(boxes, start=1):
        box.setRange(1, highest)
        box.setAccessibleName(f"{tr(title)} Z{zone}")
    return boxes


def _limit_row(boxes: list[QSpinBox], columns: int) -> QGridLayout:
    grid = QGridLayout()
    grid.setSpacing(10)
    for index, box in enumerate(boxes):
        name = tr("profile.zone_limit", zone=index + 1)
        holder = field(name, box, caps=True)
        box.setAccessibleName(f"{name} ({box.accessibleName()})")
        grid.addWidget(holder, index // columns, index % columns)
    return grid


class ProfilePage(Page):
    """One button saves every field; the photo is saved as soon as it is chosen."""

    def __init__(
        self, settings: Settings, data_folder: Path, on_changed: Callable[[Settings], None]
    ) -> None:
        super().__init__()
        self.settings = settings
        self.data_folder = data_folder
        self.on_changed = on_changed
        self.estimate: int | None = None
        self._add_title()
        self._add_tiles()
        for panel in (self._athlete(), self._hr_zones(), self._power_zones(), self._metrics()):
            self.body.addWidget(panel)
        self.body.addStretch()
        self._show_fields()

    def _add_title(self) -> None:
        self.message = Pill()
        row = QHBoxLayout()
        row.addWidget(line_label(tr("nav.profile"), "title"))
        row.addWidget(self.message)
        row.addStretch()
        row.addWidget(button("profile.default_zones", self.default_zones))
        row.addWidget(button("profile.save", self.save, "primary"))
        self.body.addLayout(row)

    def _add_tiles(self) -> None:
        self.tiles = {
            "ftp": Tile(tr("profile.ftp"), "1h"),
            "ratio": Tile(tr("profile.ratio"), "W/KG", gold=True),
            "heart": Tile(tr("settings.max_hr"), "MAX"),
        }
        row = QHBoxLayout()
        row.setSpacing(10)
        for tile in self.tiles.values():
            row.addWidget(tile, 1)
        self.body.addLayout(row)

    def _show_tiles(self) -> None:
        """Numbers that follow from what is saved."""
        settings = self.settings
        language = settings.language
        ftp, weight = settings.ftp_w, settings.weight_kg
        maximum = settings.max_heart_rate_bpm or self.estimate
        self.tiles["ftp"].show_value(str(ftp) if ftp else "—", "W" if ftp else "")
        ratio = number(ftp / weight, language, 2) if ftp and weight else "—"
        self.tiles["ratio"].show_value(ratio, "W/kg" if ftp and weight else "")
        self.tiles["heart"].show_value(str(maximum or "—"), "bpm" if maximum else "")

    def _athlete(self) -> Panel:
        panel = Panel(tr("profile.athlete"), "settings.json")
        self.photo = QLabel()
        choose = button("settings.choose_photo", self.choose_photo)
        self.remove_photo_button = button("settings.remove_photo", self.remove_photo)
        buttons = QHBoxLayout()
        buttons.addWidget(choose)
        buttons.addWidget(self.remove_photo_button)
        buttons.addStretch()
        side = QVBoxLayout()
        side.addLayout(buttons)
        side.addWidget(label(tr("profile.photo_local"), "muted"))
        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(self.photo)
        top.addLayout(side, 1)
        panel.body.addLayout(top)
        panel.body.addWidget(separator())
        panel.body.addLayout(self._body_fields())
        panel.body.addWidget(label(tr("profile.ftp_help"), "muted"))
        self.max_hr.setToolTip(tr("settings.max_hr_help"))
        panel.body.addWidget(separator())
        panel.body.addLayout(self._estimate_row())
        return panel

    def _body_fields(self) -> QGridLayout:
        self.name = QLineEdit()
        self.weight = NumberBox()
        self.weight.setDecimals(1)
        _optional(self.weight, *WEIGHT_KG_RANGE, "profile.unknown")
        self.height_box = QSpinBox()
        _optional(self.height_box, *HEIGHT_CM_RANGE, "profile.unknown")
        self.ftp = QSpinBox()
        _optional(self.ftp, *FTP_W_RANGE, "profile.unknown")
        self.max_hr = QSpinBox()
        heart = MAX_HEART_RATE_RANGE
        _optional(self.max_hr, heart.start, heart.stop - 1, "settings.automatic")
        grid = QGridLayout()
        grid.setSpacing(10)
        grid.addWidget(field(tr("setup.name"), self.name), 0, 0, 1, 2)
        for index, (name, widget) in enumerate(
            (
                (f"{tr('profile.weight')} (kg)", self.weight),
                (f"{tr('profile.height')} (cm)", self.height_box),
                (f"{tr('profile.ftp')} (W)", self.ftp),
                (f"{tr('settings.max_hr')} (bpm)", self.max_hr),
            )
        ):
            grid.addWidget(field(name, widget), 1 + index // 2, index % 2)
        return grid

    def _estimate_row(self) -> QHBoxLayout:
        self.estimate_power = Switch()
        self.estimate_power.setAccessibleName(tr("profile.estimate_power"))
        text = QVBoxLayout()
        text.setSpacing(1)
        text.addWidget(label(tr("profile.estimate_power")))
        text.addWidget(label(tr("profile.estimate_note"), "muted"))
        row = QHBoxLayout()
        row.addLayout(text, 1)
        row.addWidget(self.estimate_power)
        return row

    def _hr_zones(self) -> Panel:
        panel = Panel(tr("profile.hr_zones"), tr("profile.hr_limits"))
        self.hr_boxes = _limit_boxes(len(ZONE_LIMITS), 99, "profile.hr_zones")
        self.zone_list = label(name="figure")
        panel.body.addLayout(_limit_row(self.hr_boxes, 4))
        panel.body.addWidget(self.zone_list)
        return panel

    def _power_zones(self) -> Panel:
        panel = Panel(tr("profile.power_zones"), tr("profile.power_limits"))
        self.power_boxes = _limit_boxes(len(POWER_ZONE_LIMITS), 300, "profile.power_zones")
        self.power_list = label(name="figure")
        panel.body.addLayout(_limit_row(self.power_boxes, 3))
        panel.body.addWidget(self.power_list)
        return panel

    def _metrics(self) -> Panel:
        panel = Panel(tr("profile.metrics"))
        titles = {key: f"metric.{key}" for key in METRICS}
        titles |= {key: f"stats.{key}" for key in STATS}
        self.metric_boxes = {key: QCheckBox(tr(title)) for key, title in titles.items()}
        grid = QGridLayout()
        grid.setSpacing(8)
        for index, box in enumerate(self.metric_boxes.values()):
            grid.addWidget(box, index // 2, index % 2)
        panel.body.addLayout(grid)
        return panel

    def _show_fields(self) -> None:
        settings = self.settings
        self.name.setText(settings.athlete_name)
        self.estimate_power.setChecked(settings.estimate_power)
        self.weight.setValue(settings.weight_kg or self.weight.minimum())
        for box, value in (
            (self.height_box, settings.height_cm),
            (self.ftp, settings.ftp_w),
            (self.max_hr, settings.max_heart_rate_bpm),
        ):
            box.setValue(value or box.minimum())
        self._show_limits(settings.hr_zone_limits, settings.power_zone_limits)
        for key, check in self.metric_boxes.items():
            check.setChecked(key not in settings.hidden_metrics)
        self._show_photo()
        self._show_zones()

    def _show_limits(self, heart: Sequence[int], power: Sequence[int]) -> None:
        for boxes, limits in ((self.hr_boxes, heart), (self.power_boxes, power)):
            for box, limit in zip(boxes, limits, strict=True):
                box.setValue(limit)

    def default_zones(self) -> None:
        """Usual zones, estimate and cards. Personal data stays; nothing is saved yet."""
        self._show_limits(ZONE_LIMITS, POWER_ZONE_LIMITS)
        self.estimate_power.setChecked(True)
        for check in self.metric_boxes.values():
            check.setChecked(True)

    def show_settings(self, settings: Settings) -> None:
        """Take in a change made elsewhere without wiping what is being typed."""
        if settings == self.settings:
            return
        self.settings = settings
        self._show_fields()

    def show_heart_rate(self, estimate: int | None) -> None:
        self.estimate = estimate
        self._show_zones()

    def _show_zones(self) -> None:
        """List the saved zones in bpm and in watts."""
        self._show_tiles()
        settings = self.settings
        maximum = settings.max_heart_rate_bpm or self.estimate
        if maximum is None:
            self.zone_list.setText(tr("stats.no_heart_rate"))
        else:
            source = "settings.hr_manual" if settings.max_heart_rate_bpm else "settings.hr_auto"
            limits = settings.hr_zone_limits
            lines = [tr(source, value=maximum)]
            lines += [f"Z{n}: {zone_range(n, maximum, limits)}" for n in range(1, len(limits) + 2)]
            self.zone_list.setText("\n".join(lines))
        if not settings.ftp_w:
            self.power_list.setText(tr("profile.no_ftp"))
            return
        limits = settings.power_zone_limits
        lines = [
            f"Z{n}: {zone_range(n, settings.ftp_w, limits, 'power_zone')}"
            for n in range(1, len(limits) + 2)
        ]
        self.power_list.setText("\n".join(lines))

    def save(self) -> None:
        heart = tuple(box.value() for box in self.hr_boxes)
        power = tuple(box.value() for box in self.power_boxes)
        if not valid_limits(heart, len(ZONE_LIMITS), 99) or not valid_limits(
            power, len(POWER_ZONE_LIMITS), 300
        ):
            self.message.setText(tr("profile.error_zones"))
            return
        weight = self.weight.value()
        settings = replace(
            self.settings,
            athlete_name=self.name.text().strip(),
            weight_kg=0.0 if weight == self.weight.minimum() else round(weight, 1),
            height_cm=_value(self.height_box),
            ftp_w=_value(self.ftp),
            max_heart_rate_bpm=_value(self.max_hr),
            hr_zone_limits=heart,
            power_zone_limits=power,
            estimate_power=self.estimate_power.isChecked(),
            hidden_metrics=tuple(k for k, b in self.metric_boxes.items() if not b.isChecked()),
        )
        if self._store(settings):
            self._show_fields()
            self.on_changed(settings)

    def _store(self, settings: Settings) -> bool:
        try:
            save_settings(self.data_folder, settings)
        except OSError:
            self.message.setText(tr("settings.error_save"))
            return False
        self.settings = settings
        self.message.setText(tr("settings.saved"))
        return True

    def _show_photo(self) -> None:
        photo = self.settings.athlete_photo
        self.photo.setPixmap(avatar(photo, 56, self.devicePixelRatioF()))
        self.remove_photo_button.setVisible(bool(photo))

    def choose_photo(self) -> None:
        path = dialogs.ask_photo(self)
        if path is None:
            return
        photo = encode_photo(path)
        if photo is None:
            self.message.setText(tr("settings.error_photo"))
            return
        self._save_photo(photo)

    def remove_photo(self) -> None:
        self._save_photo("")

    def _save_photo(self, photo: str) -> None:
        # Only the photo: a name the user is still typing stays on screen, unsaved.
        settings = replace(self.settings, athlete_photo=photo)
        if self._store(settings):
            self._show_photo()
            self.on_changed(settings)
