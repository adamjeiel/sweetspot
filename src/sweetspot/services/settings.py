# SPDX-License-Identifier: GPL-3.0-only
"""The athlete profile and preferences, kept in a small JSON file."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from sweetspot.core.errors import SettingsError
from sweetspot.platform.files import atomic_write

LANGUAGES = ("pt-BR", "en")
MAX_HEART_RATE_RANGE = range(100, 231)


@dataclass(frozen=True)
class Settings:
    """Everything the user can configure."""

    library_folder: str
    language: str = "pt-BR"
    athlete_name: str = ""
    athlete_photo: str = ""  # small PNG as base64, empty without a photo
    max_heart_rate_bpm: int = 0  # 0 means estimated from the rides


def load_settings(data_folder: Path) -> Settings:
    """Read the settings. A missing file means first use, so defaults apply.

    A damaged file is an error: silently using another activity folder would
    make the user's files look lost.
    """
    defaults = Settings(library_folder=str(data_folder / "activities"))
    try:
        text = (data_folder / "settings.json").read_text(encoding="utf-8")
    except FileNotFoundError:
        return defaults
    except (OSError, UnicodeError) as exc:
        raise SettingsError("settings.error_unreadable") from exc
    try:
        settings = Settings(**{**asdict(defaults), **json.loads(text)})
    except (ValueError, TypeError) as exc:
        raise SettingsError("settings.error_unreadable") from exc
    texts = (
        settings.library_folder,
        settings.language,
        settings.athlete_name,
        settings.athlete_photo,
    )
    heart = settings.max_heart_rate_bpm
    if (
        settings.language not in LANGUAGES
        or not all(isinstance(value, str) for value in texts)
        or type(heart) is not int
        or (heart != 0 and heart not in MAX_HEART_RATE_RANGE)
    ):
        raise SettingsError("settings.error_unreadable")
    return settings


def save_settings(data_folder: Path, settings: Settings) -> None:
    """Write the whole file or keep the old one."""
    text = json.dumps(asdict(settings), ensure_ascii=False, indent=2)
    atomic_write(data_folder / "settings.json", text.encode("utf-8"))
