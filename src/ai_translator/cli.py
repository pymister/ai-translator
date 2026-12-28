"""CLI fallback, intentionally free of any GUI toolkit.

Used by ``ai-translator --translate-once`` (e.g. a GNOME keyboard shortcut
binding). It only needs pyperclip / the clipboard module, not a GUI.

Unlike the hotkey / button path, the CLI does NOT auto-copy a
selection first: it translates whatever is already in the clipboard.
"""

from __future__ import annotations

from .clipboard import get_default_clipboard
from .config import Config, load_config
from .i18n import set_language
from .translator import TranslatorError, translate


def run_translate_once(config: Config | None = None) -> int:
    cfg = config or load_config()
    set_language(cfg.effective_ui_language())
    try:
        clipboard = get_default_clipboard()
        text = clipboard.get_text()
        result = translate(text, cfg.effective_api_key(), model=cfg.model,
                           base_url=cfg.base_url,
                           target_language=cfg.effective_target_language())
    except TranslatorError as exc:
        print(f"ai-translator: {exc}")
        return 1
    except Exception as exc:  # clipboard backend missing, etc. — no traceback
        print(f"ai-translator: {exc}")
        return 1
    clipboard.set_text(result)
    print(result)
    return 0
