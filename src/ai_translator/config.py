"""Config handling (v1.1.1).

Stored in ``~/.config/ai-translator/config.json`` (mode 600):

* ``provider`` — one of providers.PROVIDERS (default ``"deepseek"``);
  selecting a provider auto-fills ``base_url`` / ``model``.
* ``api_key`` — the key for the selected provider. The environment
  variable ``DEEPSEEK_API_KEY`` still takes precedence, but only
  when the provider is DeepSeek; for other providers the key must
  come from the config file.
* ``target_language`` — e.g. ``"English"`` (default).
* ``hotkey`` — v1.1.1 has NO default hotkey: an empty value means
  "not set", and the app must prompt the user to set a hotkey
  before it can translate. Old config files that already contain
  a valid hotkey keep it; invalid values become empty instead of
  silently falling back to a default. Old files may still contain
  a ``secondary_hotkey`` key (from v1.1.0); it is ignored.
* ``ui_language`` — ``"auto"`` (default: follow the system locale
  on every launch), ``"zh"`` or ``"en"``. An explicit choice wins
  over auto-detection.

The API key is never hardcoded and never committed; see .gitignore.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from .i18n import SUPPORTED_LANGUAGES, resolve_language
from .providers import (
    DEFAULT_PROVIDER,
    DEFAULT_TARGET_LANGUAGE,
    TARGET_LANGUAGE_VALUES,
    is_known_provider,
    provider_defaults,
)

# Backwards-compatible names (v1.0 code imported these).
DEFAULT_MODEL = "deepseek-chat"
DEFAULT_BASE_URL = "https://api.deepseek.com/v1"


def config_dir() -> Path:
    """Per-OS config directory.

    Linux: ``~/.config/ai-translator``; Windows:
    ``%APPDATA%\\ai-translator``; macOS:
    ``~/Library/Application Support/ai-translator``.
    """
    import platform

    system = platform.system()
    if system == "Windows":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "ai-translator"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "ai-translator"
    return Path.home() / ".config" / "ai-translator"


def default_config_path() -> Path:
    return config_dir() / "config.json"


@dataclass
class Config:
    api_key: str = ""
    provider: str = DEFAULT_PROVIDER
    model: str = DEFAULT_MODEL
    base_url: str = DEFAULT_BASE_URL
    target_language: str = DEFAULT_TARGET_LANGUAGE
    ui_language: str = "auto"
    hotkey: str = ""
    # Translation style: "concise" (default), "formal" or "casual".
    translation_style: str = "concise"
    # Start on login (per-OS autostart, see autostart.py). Default off.
    autostart: bool = False
    # UI appearance (CustomTkinter): "system" (default, follows the
    # OS light/dark setting), "light" or "dark".
    appearance_mode: str = "system"

    def effective_api_key(self) -> str:
        """Env var wins over the file, but only for DeepSeek.

        ``DEEPSEEK_API_KEY`` is a DeepSeek key; using it for another
        provider would send the wrong key to the wrong service.
        """
        if self.effective_provider() == "deepseek":
            return os.environ.get("DEEPSEEK_API_KEY", "").strip() or self.api_key.strip()
        return self.api_key.strip()

    def effective_provider(self) -> str:
        return self.provider if is_known_provider(self.provider) else DEFAULT_PROVIDER

    def effective_target_language(self) -> str:
        if self.target_language in TARGET_LANGUAGE_VALUES:
            return self.target_language
        return DEFAULT_TARGET_LANGUAGE

    def effective_appearance_mode(self) -> str:
        """Validated appearance mode; "system" is the default."""
        if self.appearance_mode in ("system", "light", "dark"):
            return self.appearance_mode
        return "system"

    def effective_translation_style(self) -> str:
        """Validated translation style; "concise" is the default."""
        from .translator import TRANSLATION_STYLE_VALUES

        if self.translation_style in TRANSLATION_STYLE_VALUES:
            return self.translation_style
        return "concise"

    def effective_ui_language(self) -> str:
        """Resolved UI language: "zh" or "en" (auto follows the system)."""
        setting = self.ui_language if self.ui_language in SUPPORTED_LANGUAGES else "auto"
        return resolve_language(setting)

    def effective_hotkey(self) -> str | None:
        """Validated hotkey, or None when not set.

        v1.1.1: no default — an empty or invalid value means "not set".
        """
        if not str(self.hotkey or "").strip():
            return None
        try:
            from .hotkey import validate_hotkey

            return validate_hotkey(self.hotkey)
        except Exception:
            return None

    def has_hotkey(self) -> bool:
        return self.effective_hotkey() is not None

    def is_setup_complete(self) -> bool:
        """True when the app has everything it needs to translate."""
        return bool(self.effective_api_key()) and self.has_hotkey()

    def apply_provider(self, provider_id: str) -> None:
        """Switch provider, auto-filling its base URL and default model.

        Custom keeps whatever base URL / model are already set.
        """
        provider_id = provider_id if is_known_provider(provider_id) else DEFAULT_PROVIDER
        self.provider = provider_id
        if provider_id != "custom":
            defaults = provider_defaults(provider_id)
            self.base_url = defaults["base_url"]
            self.model = defaults["model"]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["provider"] = self.effective_provider()
        data["target_language"] = self.effective_target_language()
        data["ui_language"] = (
            self.ui_language if self.ui_language in SUPPORTED_LANGUAGES else "auto"
        )
        data["hotkey"] = self.effective_hotkey() or ""
        data["translation_style"] = self.effective_translation_style()
        data["autostart"] = bool(self.autostart)
        data["appearance_mode"] = self.effective_appearance_mode()
        data.pop("secondary_hotkey", None)
        # Never persist a key that came from the environment.
        if os.environ.get("DEEPSEEK_API_KEY") and self.effective_provider() == "deepseek":
            data["api_key"] = self.api_key
        return data


def load_config(path: Path | None = None) -> Config:
    path = path or default_config_path()
    if not path.exists():
        return Config()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return Config()
    if not isinstance(data, dict):
        return Config()
    provider = str(data.get("provider", "") or "")
    if not is_known_provider(provider):
        provider = DEFAULT_PROVIDER
    # Model / base URL: fill from the provider defaults when absent;
    # keep whatever the file says otherwise (including Custom).
    defaults = provider_defaults(provider)
    model = str(data.get("model", "") or "") or defaults["model"]
    base_url = str(data.get("base_url", "") or "") or defaults["base_url"]
    target_language = str(data.get("target_language", "") or "")
    if target_language not in TARGET_LANGUAGE_VALUES:
        target_language = DEFAULT_TARGET_LANGUAGE
    ui_language = str(data.get("ui_language", "") or "")
    if ui_language not in SUPPORTED_LANGUAGES:
        ui_language = "auto"
    translation_style = str(data.get("translation_style", "") or "")
    if translation_style not in ("concise", "formal", "casual"):
        translation_style = "concise"
    autostart = bool(data.get("autostart", False))
    appearance_mode = str(data.get("appearance_mode", "") or "")
    if appearance_mode not in ("system", "light", "dark"):
        appearance_mode = "system"

    def _hotkey(raw) -> str:
        if raw is None or not str(raw).strip():
            return ""
        try:
            from .hotkey import validate_hotkey

            return validate_hotkey(raw)
        except Exception:
            return ""

    return Config(
        api_key=str(data.get("api_key", "") or ""),
        provider=provider,
        model=model,
        base_url=base_url,
        target_language=target_language,
        ui_language=ui_language,
        hotkey=_hotkey(data.get("hotkey", "")),
        translation_style=translation_style,
        autostart=autostart,
        appearance_mode=appearance_mode,
        # data.get("secondary_hotkey") is deliberately ignored:
        # v1.2.0 has a single hotkey, but old files still carry it.
    )


def save_config(config: Config, path: Path | None = None) -> Path:
    path = path or default_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the file readable only by the owner: it may contain an API key.
    path.write_text(json.dumps(config.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path
