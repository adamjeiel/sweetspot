# SPDX-License-Identifier: GPL-3.0-only
"""Turn message keys into text in the chosen language."""

import json
import logging
from pathlib import Path

LOCALES = Path(__file__).parent / "locales"
DEFAULT_LANGUAGE = "pt-BR"

logger = logging.getLogger(__name__)


def _load(language: str) -> dict[str, str]:
    messages: dict[str, str] = json.loads(
        (LOCALES / f"{language}.json").read_text(encoding="utf-8")
    )
    return messages


_messages = _load(DEFAULT_LANGUAGE)


def set_language(language: str) -> None:
    """Choose the language of every later call to tr."""
    global _messages
    _messages = _load(language)


def tr(key: str, **params: object) -> str:
    """Return the text of a key, filling {placeholders}.

    A missing key or placeholder must not crash the screen, so what is
    available is shown and the problem goes to the log.
    """
    text = _messages.get(key)
    if text is None:
        logger.error("Missing translation key: %s", key)
        return key
    try:
        return text.format(**params)
    except KeyError:
        logger.error("Missing parameter for translation key: %s", key)
        return text
