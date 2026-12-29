# SPDX-License-Identifier: GPL-3.0-only
"""The AI gets only the chosen data, and the key stays private. No real network."""

import json
import os
import zipfile
from datetime import date, datetime
from pathlib import Path
from urllib.error import URLError

import pytest

from sweetspot.core.activity import Activity, Modality
from sweetspot.core.errors import AssistantError
from sweetspot.integrations import gemini
from sweetspot.services.assistant import (
    KEY_FILE,
    Selection,
    data_text,
    load_config,
    remove_config,
    save_config,
    selected_activities,
)
from sweetspot.services.backup import create_backup
from sweetspot.services.import_activity import prepare_gpx, save_activity
from sweetspot.services.startup import Session, start

NOW = datetime(2026, 1, 10)


def ride(tmp_path: Path) -> tuple[Session, Activity]:
    points = "".join(
        f'<trkpt lat="12.3456" lon="{i / 10000}"><ele>{700 + i}</ele>'
        f"<time>2026-01-01T10:00:{i:02d}Z</time></trkpt>"
        for i in range(30)
    )
    source = tmp_path / "secret-street.gpx"
    source.write_text(f"<gpx><trk><name>Home loop</name><trkseg>{points}</trkseg></trk></gpx>")
    session = start(tmp_path / "data", NOW)
    library = Path(session.settings.library_folder)
    preview = prepare_gpx(session.connection, source)
    return session, save_activity(session.connection, library, preview, Modality.ROAD)


def reply(text: str) -> bytes:
    parts = [{"text": "thinking", "thought": True}, {"text": text}]
    return json.dumps({"candidates": [{"content": {"parts": parts}}]}).encode()


def test_only_the_chosen_fields_are_sent(tmp_path: Path) -> None:
    session, saved = ride(tmp_path)
    rides = selected_activities(session.connection, Selection(), NOW.date())
    text = data_text(rides, ("distance_km", "date"))
    assert "date,distance_km\n2026-01-01," in text
    for private in ("Home loop", "12.3456", "secret-street", saved.file_hash, saved.file_path):
        assert private not in text
    assert "Home loop" in data_text(rides, ("title",))


def test_selection_by_period_and_by_ride(tmp_path: Path) -> None:
    session, saved = ride(tmp_path)
    today = date(2026, 3, 1)
    assert selected_activities(session.connection, Selection(days=30), today) == []
    assert selected_activities(session.connection, Selection(), today) == [saved]
    one = Selection(activity_id=saved.id, days=30)
    assert selected_activities(session.connection, one, today) == [saved]


def test_totals_and_averages_come_ready(tmp_path: Path) -> None:
    session, saved = ride(tmp_path)
    text = data_text([saved, saved], ("distance_km",))
    assert text.startswith("rides: 2\ndistance_km: total ")
    assert "average per ride" in text


def test_key_is_private_and_stays_out_of_backups(tmp_path: Path) -> None:
    session, _ = ride(tmp_path)
    data = tmp_path / "data"
    assert load_config(data) is None
    save_config(data, " secret-key-123 ", "")
    config = load_config(data)
    assert config is not None and config.key == "secret-key-123"
    if os.name == "posix":
        assert (data / KEY_FILE).stat().st_mode & 0o077 == 0
    backup = create_backup(session.connection, data, tmp_path / "b.zip")
    with zipfile.ZipFile(backup.path) as archive:
        assert KEY_FILE not in archive.namelist()
        assert all(b"secret-key-123" not in archive.read(name) for name in archive.namelist())
    remove_config(data)
    assert load_config(data) is None
    with pytest.raises(AssistantError):
        save_config(data, "two words", "")


def test_request_carries_the_key_only_in_a_header() -> None:
    sent: list[tuple[str, dict[str, str], bytes]] = []

    def send(url: str, headers: dict[str, str], body: bytes) -> tuple[int, bytes]:
        sent.append((url, headers, body))
        return 200, reply("Well done")

    turns = [("user", "Hi"), ("model", "Hello"), ("user", "More?")]
    assert gemini.ask("secret-key", "gemini-flash-latest", "Rules", turns, send) == "Well done"
    ((url, headers, body),) = sent
    assert url.startswith("https://generativelanguage.googleapis.com/")
    assert "secret-key" not in url and b"secret-key" not in body
    assert headers["x-goog-api-key"] == "secret-key"
    assert [turn["role"] for turn in json.loads(body)["contents"]] == ["user", "model", "user"]


@pytest.mark.parametrize(
    ("status", "content", "key"),
    [
        (400, b'{"reason": "API_KEY_INVALID"}', "assistant.error_key"),
        (403, b"", "assistant.error_key"),
        (404, b"", "assistant.error_model"),
        (429, b"", "assistant.error_quota"),
        (500, b"", "assistant.error_server"),
        (200, b"{}", "assistant.error_empty"),
        (200, b"not json", "assistant.error_empty"),
    ],
)
def test_failures_become_clear_messages(status: int, content: bytes, key: str) -> None:
    with pytest.raises(AssistantError) as failure:
        gemini.ask("k", "m", "", [("user", "q")], lambda *_: (status, content))
    assert failure.value.message_key == key


def test_offline_and_strange_model_names() -> None:
    def offline(*_: object) -> tuple[int, bytes]:
        raise URLError("no network")

    with pytest.raises(AssistantError) as failure:
        gemini.ask("k", "m", "", [("user", "q")], offline)
    assert failure.value.message_key == "assistant.error_network"
    with pytest.raises(AssistantError):
        gemini.ask("k", "../other?x=", "", [("user", "q")], offline)
