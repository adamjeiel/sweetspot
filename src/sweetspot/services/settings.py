# SPDX-License-Identifier: GPL-3.0-only
"""The athlete profile and preferences, kept in a small JSON file."""

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from sweetspot.core.errors import SettingsError
from sweetspot.core.zones import POWER_ZONE_LIMITS, ZONE_LIMITS, valid_limits
from sweetspot.platform.files import atomic_write

LANGUAGES = ("pt-BR", "en", "es")
THEMES = ("default", "eink", "gruvbox", "catppuccin")
MAX_HEART_RATE_RANGE = range(100, 231)
# Keys of the earlier picture map. The yes given to that server does not carry over.
OLD_KEYS = ("online_map", "map_url")
DEFAULT_MAP_URL = "https://tiles.openfreemap.org/planet/latest/{z}/{x}/{y}.pbf"
# 0 is always accepted and means "not informed".
WEIGHT_KG_RANGE = (30, 250)
HEIGHT_CM_RANGE = (100, 230)
FTP_W_RANGE = (50, 600)


@dataclass(frozen=True)
class Settings:
    """Everything the user can configure."""

    library_folder: str
    language: str = "pt-BR"
    athlete_name: str = ""
    athlete_photo: str = ""  # small PNG as base64, empty without a photo
    max_heart_rate_bpm: int = 0  # 0 means estimated from the rides
    show_map: bool = False  # nothing goes to the network unless the user asks
    tile_url: str = DEFAULT_MAP_URL  # can change provider without a new version
    weight_kg: float = 0.0
    height_cm: int = 0
    ftp_w: int = 0
    hr_zone_limits: tuple[int, ...] = ZONE_LIMITS  # % of the maximum heart rate
    power_zone_limits: tuple[int, ...] = POWER_ZONE_LIMITS  # % of the FTP
    hidden_metrics: tuple[str, ...] = ()  # a new metric shows up by default
    estimate_power: bool = True  # for rides without a power meter
    advanced_mode: bool = False  # more color and the analysis screen
    theme: str = "default"
    dark_mode: bool = False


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
        stored = {k: v for k, v in json.loads(text).items() if k not in OLD_KEYS}
        settings = Settings(**{**asdict(defaults), **stored})
    except (ValueError, TypeError, AttributeError) as exc:
        raise SettingsError("settings.error_unreadable") from exc
    texts = (
        settings.library_folder,
        settings.language,
        settings.athlete_name,
        settings.athlete_photo,
        settings.tile_url,
    )
    heart = settings.max_heart_rate_bpm
    if (
        settings.language not in LANGUAGES
        or not all(isinstance(value, str) for value in texts)
        or type(heart) is not int
        or type(settings.show_map) is not bool
        or type(settings.advanced_mode) is not bool
        or settings.theme not in THEMES
        or type(settings.dark_mode) is not bool
        or not str(settings.tile_url).startswith("https://")
        or (heart != 0 and heart not in MAX_HEART_RATE_RANGE)
    ):
        raise SettingsError("settings.error_unreadable")
    return _checked_profile(settings)


def _checked_profile(settings: Settings) -> Settings:
    """Validate the body and zone values; JSON lists become tuples."""
    lists = (settings.hr_zone_limits, settings.power_zone_limits, settings.hidden_metrics)
    if not all(isinstance(value, list | tuple) for value in lists):
        raise SettingsError("settings.error_unreadable")
    hr = tuple(settings.hr_zone_limits)
    power = tuple(settings.power_zone_limits)
    hidden = tuple(settings.hidden_metrics)
    numbers = (
        (settings.weight_kg, WEIGHT_KG_RANGE, (int, float)),
        (settings.height_cm, HEIGHT_CM_RANGE, (int,)),
        (settings.ftp_w, FTP_W_RANGE, (int,)),
    )
    if (
        any(
            type(value) not in kinds or not (value == 0 or low <= value <= high)
            for value, (low, high), kinds in numbers
        )
        or not valid_limits(hr, len(ZONE_LIMITS), 99)
        or not valid_limits(power, len(POWER_ZONE_LIMITS), 300)
        or not all(isinstance(key, str) for key in hidden)
        or type(settings.estimate_power) is not bool
    ):
        raise SettingsError("settings.error_unreadable")
    return replace(settings, hr_zone_limits=hr, power_zone_limits=power, hidden_metrics=hidden)


def save_settings(data_folder: Path, settings: Settings) -> None:
    """Write the whole file or keep the old one."""
    text = json.dumps(asdict(settings), ensure_ascii=False, indent=2)
    atomic_write(data_folder / "settings.json", text.encode("utf-8"))
