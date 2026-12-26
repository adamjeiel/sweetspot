# SPDX-License-Identifier: GPL-3.0-only
"""Choosing a language and coping with missing text."""

from collections.abc import Iterator

import pytest

from sweetspot.i18n import translator
from sweetspot.i18n.translator import set_language, tr


@pytest.fixture(autouse=True)
def restore_language() -> Iterator[None]:
    yield
    set_language(translator.DEFAULT_LANGUAGE)


def test_language_changes_the_text() -> None:
    assert tr("activity.error_not_found") == "Atividade não encontrada."
    set_language("en")
    assert tr("activity.error_not_found") == "Activity not found."


def test_fills_placeholders() -> None:
    assert "(running)" in tr("import.error_not_cycling", type="running")


def test_missing_key_or_parameter_does_not_crash() -> None:
    assert tr("no.such.key") == "no.such.key"
    assert "{type}" in tr("import.error_not_cycling")
