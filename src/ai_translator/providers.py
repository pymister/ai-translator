"""Translation providers (v1.1).

All providers speak the OpenAI-compatible chat-completions API: the
app POSTs ``<base_url>/chat/completions`` (see
:func:`ai_translator.translator.chat_completions_url`) with a Bearer
key. The base URLs below are the values the provider's own
OpenAI-compatible documentation uses as the client ``base_url``:

* DeepSeek — ``https://api.deepseek.com/v1`` (client base; the old
  host-only form ``https://api.deepseek.com`` is still accepted and
  normalised to the same endpoint).
* OpenAI — ``https://api.openai.com`` (client base; ``/v1`` is added
  by the request builder).
* Qwen / Alibaba Model Studio — Beijing shared domain
  ``https://dashscope.aliyuncs.com/compatible-mode/v1``.
* Moonshot Kimi — China endpoint ``https://api.moonshot.cn/v1``.
  The default model is ``kimi-k3``: the ``moonshot-v1-*`` models were
  retired on 2026-08-31, so ``moonshot-v1-8k`` no longer works.
  The model field stays editable if the user prefers another Kimi
  model.
* Zhipu GLM — ``https://open.bigmodel.cn/api/paas/v4``.
* Google Gemini — OpenAI-compatible endpoint
  ``https://generativelanguage.googleapis.com/v1beta/openai/``.
"""

from __future__ import annotations

# id -> (display label, base_url, default model, where to get a key)
PROVIDERS: dict[str, dict[str, str]] = {
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
        "key_url": "https://platform.deepseek.com",
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com",
        "model": "gpt-4o-mini",
        "key_url": "https://platform.openai.com/api-keys",
    },
    "qwen": {
        "label": "通义千问 Qwen",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-turbo",
        "key_url": "https://bailian.console.aliyun.com/",
    },
    "moonshot": {
        "label": "Moonshot Kimi",
        "base_url": "https://api.moonshot.cn/v1",
        "model": "kimi-k3",
        "key_url": "https://platform.moonshot.cn/",
    },
    "zhipu": {
        "label": "智谱 GLM",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4-flash",
        "key_url": "https://open.bigmodel.cn/",
    },
    "gemini": {
        "label": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "model": "gemini-2.0-flash",
        "key_url": "https://aistudio.google.com/apikey",
    },
    "custom": {
        "label": "自定义 Custom",
        "base_url": "",
        "model": "",
        "key_url": "",
    },
}

DEFAULT_PROVIDER = "deepseek"

# Target languages: (value stored in config / used in the prompt,
# Chinese display label). English is the default.
TARGET_LANGUAGES: list[tuple[str, str]] = [
    ("English", "英语 English"),
    ("Japanese", "日语 Japanese"),
    ("Korean", "韩语 Korean"),
    ("French", "法语 French"),
    ("German", "德语 German"),
    ("Spanish", "西班牙语 Spanish"),
    ("Russian", "俄语 Russian"),
    ("Portuguese", "葡萄牙语 Portuguese"),
    ("Italian", "意大利语 Italian"),
    ("Arabic", "阿拉伯语 Arabic"),
    ("Chinese Simplified", "简体中文 Chinese Simplified"),
]

TARGET_LANGUAGE_VALUES = [value for value, _label in TARGET_LANGUAGES]
DEFAULT_TARGET_LANGUAGE = "English"


def provider_defaults(provider_id: str) -> dict[str, str]:
    """Default base URL / model for a provider id (empty for Custom)."""
    info = PROVIDERS.get(provider_id or "", {})
    return {"base_url": info.get("base_url", ""), "model": info.get("model", "")}


def is_known_provider(provider_id: str) -> bool:
    return provider_id in PROVIDERS
