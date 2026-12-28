# SPDX-License-Identifier: GPL-3.0-only
"""An older settings file still opens; impossible profile values do not."""

import json
from pathlib import Path

import pytest

from sweetspot.core.errors import SettingsError
from sweetspot.services.settings import load_settings, save_settings


def write(folder: Path, **values: object) -> None:
    text = json.dumps({"library_folder": str(folder), **values})
    (folder / "settings.json").write_text(text, encoding="utf-8")


def test_old_file_gets_the_defaults_and_round_trips(tmp_path: Path) -> None:
    write(tmp_path, athlete_name="Ana")
    settings = load_settings(tmp_path)
    assert (settings.weight_kg, settings.ftp_w, settings.hidden_metrics) == (0, 0, ())
    save_settings(tmp_path, settings)
    assert load_settings(tmp_path) == settings


@pytest.mark.parametrize(
    "values",
    [{"weight_kg": 5}, {"ftp_w": "200"}, {"hr_zone_limits": [60, 60, 80, 90]}, {"height_cm": True}],
)
def test_bad_values_are_rejected(tmp_path: Path, values: dict[str, object]) -> None:
    write(tmp_path, **values)
    with pytest.raises(SettingsError):
        load_settings(tmp_path)
