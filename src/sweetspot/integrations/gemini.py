# SPDX-License-Identifier: GPL-3.0-only
"""Send a conversation to the Google Gemini API with the user's own key."""

import json
import logging
import re
from collections.abc import Callable
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from sweetspot.core.errors import AssistantError

BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
TIMEOUT_S = 120
LARGEST_ANSWER = 5_000_000  # bytes
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
Turn = tuple[str, str]  # "user" or "model", and the text
# Takes address, headers and body; returns status and content.
Post = Callable[[str, dict[str, str], bytes], tuple[int, bytes]]

logger = logging.getLogger(__name__)


class _NoRedirect(HTTPRedirectHandler):
    """A redirect would carry the key to another address."""

    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


def post(url: str, headers: dict[str, str], body: bytes) -> tuple[int, bytes]:
    request = Request(url, data=body, headers=headers, method="POST")
    try:
        with build_opener(_NoRedirect).open(request, timeout=TIMEOUT_S) as response:
            return response.status, response.read(LARGEST_ANSWER)
    except HTTPError as error:
        return error.code, error.read(LARGEST_ANSWER)


def _error_key(status: int, content: bytes) -> str:
    if status in (401, 403) or b"API_KEY_INVALID" in content:
        return "assistant.error_key"
    if status == 404:
        return "assistant.error_model"
    if status == 429:
        return "assistant.error_quota"
    return "assistant.error_server"


def _answer_text(content: bytes) -> str:
    try:
        candidate = json.loads(content)["candidates"][0]
        parts = candidate["content"]["parts"]
        # "thought" parts are the model's reasoning, not its answer.
        text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
        raise AssistantError("assistant.error_empty") from exc
    if not text.strip():
        raise AssistantError("assistant.error_empty")
    return text.strip()


def ask(
    key: str, model: str, instructions: str, turns: list[Turn], send: Post | None = None
) -> str:
    """Return the next answer. The key travels in a header, never in the address."""
    if not MODEL_NAME.fullmatch(model):
        raise AssistantError("assistant.error_model")
    body = {
        "system_instruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": role, "parts": [{"text": text}]} for role, text in turns],
    }
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    url = f"{BASE_URL}/{model}:generateContent"
    try:
        status, content = (send or post)(url, headers, json.dumps(body).encode("utf-8"))
    except (URLError, OSError, ValueError) as exc:
        # The exception is not logged: a bad key would appear in its message.
        logger.warning("Could not reach Gemini (%s)", type(exc).__name__)
        raise AssistantError("assistant.error_network") from None
    if status != 200:
        logger.warning("Gemini answered with status %d", status)
        raise AssistantError(_error_key(status, content))
    return _answer_text(content)
