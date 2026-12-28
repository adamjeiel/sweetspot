# SPDX-License-Identifier: GPL-3.0-only
"""Check that every language has the same translation keys."""

import json
from pathlib import Path

LOCALES = Path(__file__).parents[2] / "src" / "sweetspot" / "i18n" / "locales"


def test_languages_have_the_same_keys() -> None:
    keys = {
        path.stem: set(json.loads(path.read_text(encoding="utf-8")))
        for path in LOCALES.glob("*.json")
    }
    assert set(keys) == {"pt-BR", "en", "es"}
    assert keys["pt-BR"] == keys["en"] == keys["es"]
