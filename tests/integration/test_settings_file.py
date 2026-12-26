# SPDX-License-Identifier: GPL-3.0-only
"""Settings survive a round trip and a damaged file is never ignored."""

from pathlib import Path

import pytest

from sweetspot.core.errors import SettingsError
from sweetspot.services.settings import Settings, load_settings, save_settings


def test_first_use_has_defaults(tmp_path: Path) -> None:
    assert load_settings(tmp_path) == Settings(str(tmp_path / "activities"))


def test_saved_settings_are_read_back(tmp_path: Path) -> None:
    settings = Settings("folder", "en", "João")
    save_settings(tmp_path, settings)
    assert load_settings(tmp_path) == settings


@pytest.mark.parametrize("content", ["{", "[1]", '{"language": "xx"}', '{"athlete_name": 3}'])
def test_damaged_file_is_an_error(tmp_path: Path, content: str) -> None:
    (tmp_path / "settings.json").write_text(content)
    with pytest.raises(SettingsError):
        load_settings(tmp_path)
