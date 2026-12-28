"""Translation via any OpenAI-compatible chat-completions API.

The provider (DeepSeek by default, or OpenAI / Qwen / Moonshot /
Zhipu / Gemini / Custom — see providers.py) is chosen in Settings;
only its base URL, model and API key differ. No real API key is
needed to test this module: ``translate()`` accepts an injectable
``request_fn`` that is used by the tests to mock the HTTP call.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

from .i18n import t

DEFAULT_TARGET_LANGUAGE = "English"

# Translation styles: (value, prompt sentence). Default is "concise".
TRANSLATION_STYLES: list[tuple[str, str]] = [
    ("concise", "简洁 Concise"),
    ("formal", "正式 Formal"),
    ("casual", "口语 Casual"),
]
TRANSLATION_STYLE_VALUES = [value for value, _label in TRANSLATION_STYLES]
DEFAULT_TRANSLATION_STYLE = "concise"
_STYLE_SENTENCES = {
    "concise": "Be concise: prefer the shortest natural wording that keeps the full meaning.",
    "formal": "Use a formal, polite register.",
    "casual": "Use a casual, conversational register.",
}


def build_system_prompt(target_language: str = DEFAULT_TARGET_LANGUAGE,
                        style: str = DEFAULT_TRANSLATION_STYLE) -> str:
    """System prompt: auto-detect the source, translate into *target_language*.

    The source language is never assumed: the model detects it from
    the user's text. If the text is already in the target language,
    it is returned as-is.
    """
    target = (target_language or DEFAULT_TARGET_LANGUAGE).strip()
    style = style if style in TRANSLATION_STYLE_VALUES else DEFAULT_TRANSLATION_STYLE
    prompt = (
        f"You are a professional translator. "
        f"First detect the source language of the user's text automatically; "
        f"do not assume it is any particular language. "
        f"Then translate the text into natural, idiomatic {target}. "
        f"If the text is already in {target}, return it as-is. "
        f"{_STYLE_SENTENCES[style]} "
        "Preserve the original tone, meaning, and formatting "
        "(including line breaks). "
        f"Return ONLY the {target} translation. "
        "No explanation, no notes, no quotation marks around the "
        "whole translation."
    )
    return prompt


# Backwards-compatible name (v1.0 code imported SYSTEM_PROMPT).
SYSTEM_PROMPT = build_system_prompt(DEFAULT_TARGET_LANGUAGE)


class TranslatorError(Exception):
    """Raised for empty input, missing key, or API failures (shown to the user)."""


def build_messages(text: str, target_language: str = DEFAULT_TARGET_LANGUAGE,
                   style: str = DEFAULT_TRANSLATION_STYLE) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": build_system_prompt(target_language, style)},
        {"role": "user", "content": text},
    ]


def build_payload(text: str, model: str, target_language: str = DEFAULT_TARGET_LANGUAGE,
                  style: str = DEFAULT_TRANSLATION_STYLE) -> dict:
    return {"model": model, "messages": build_messages(text, target_language, style),
            "temperature": 0.3}


def chat_completions_url(base_url: str) -> str:
    """Return the chat-completions endpoint for an OpenAI-compatible base URL.

    Provider docs give the base URL in two forms: a client ``base_url``
    that already ends in a version path (``.../v1``,
    ``.../compatible-mode/v1``, ``.../api/paas/v4``,
    ``.../v1beta/openai``) — append only ``/chat/completions`` — and
    a bare host (``https://api.deepseek.com``,
    ``https://api.openai.com``) — append ``/v1/chat/completions``.
    A full ``.../chat/completions`` URL is used as-is.
    """
    url = (base_url or "").strip().rstrip("/")
    if not url:
        raise TranslatorError(t("err_no_provider"))
    if url.endswith("/chat/completions"):
        return url
    if url.endswith(("/v1", "/v4", "/compatible-mode/v1", "/v1beta/openai")):
        return url + "/chat/completions"
    return url + "/v1/chat/completions"


def _default_request(base_url: str, api_key: str, payload: dict) -> dict:
    url = chat_completions_url(base_url)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8")
        except Exception:
            detail = ""
        raise TranslatorError(f"API error {exc.code}: {detail or exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise TranslatorError(f"Network error calling the translation service: {exc.reason}") from exc


def translate(
    text: str,
    api_key: str,
    *,
    model: str = "deepseek-chat",
    base_url: str = "https://api.deepseek.com/v1",
    target_language: str = DEFAULT_TARGET_LANGUAGE,
    style: str = DEFAULT_TRANSLATION_STYLE,
    request_fn: Callable[[dict], dict] | None = None,
) -> str:
    """Translate *text* into *target_language* (source auto-detected).

    *style* is "concise" (default), "formal" or "casual".
    Returns only the translation.
    """
    text = (text or "").strip()
    if not text:
        raise TranslatorError(t("err_empty"))
    if not (api_key or "").strip():
        raise TranslatorError(t("err_no_key"))
    payload = build_payload(text, model, target_language, style)
    data = (request_fn or (lambda p: _default_request(base_url, api_key, p)))(payload)
    try:
        result = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise TranslatorError(f"Unexpected API response: {data!r}") from exc
    result = (result or "").strip()
    if not result:
        raise TranslatorError("The service returned an empty translation.")
    return result
