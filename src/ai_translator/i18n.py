"""UI language support (v1.1).

Languages: Chinese (``"zh"``) and English (``"en"``). The setting
stored in the config file is ``"auto"`` (default), ``"zh"`` or
``"en"``:

* ``"auto"`` — follow the system locale on every launch:
  ``LANG`` / ``LC_ALL`` / ``locale.getlocale()`` starting with
  ``zh`` (zh_CN, zh_TW, zh_HK, …) means Chinese, anything else
  means English.
* An explicit ``"zh"`` / ``"en"`` choice wins over auto-detection
  and is stored in the config file.

Use :func:`t` for every user-visible string. The module keeps one
explicit language override (set by the app at startup from the
config); when no override is set, :func:`t` resolves the language
from the system locale each time, so library code (e.g. the
translator's error messages) works without the app having run.
"""

from __future__ import annotations

import locale
import os

SUPPORTED_LANGUAGES = ("auto", "zh", "en")
LANGUAGE_LABELS = {
    "auto": "跟随系统 Auto (follow system)",
    "zh": "中文",
    "en": "English",
}

_STRINGS: dict[str, dict[str, str]] = {
    "app_title": {
        "zh": "ai-translator 翻译助手",
        "en": "ai-translator",
    },
    "app_heading": {
        "zh": "ai-translator 翻译助手",
        "en": "ai-translator",
    },
    "app_usage": {
        "zh": "用法：选中一段文字，按快捷键翻译，译文自动进剪贴板。",
        "en": "Usage: select some text, press a hotkey, and the translation goes to the clipboard.",
    },
    "hotkey_label": {
        "zh": "快捷键：{hotkeys}",
        "en": "Hotkey: {hotkeys}",
    },
    "hotkey_not_set": {
        "zh": "未设置快捷键",
        "en": "No hotkey set",
    },
    "status_waiting": {
        "zh": "运行中，等待快捷键…",
        "en": "Running, waiting for a hotkey…",
    },
    "status_translating": {
        "zh": "正在翻译…",
        "en": "Translating…",
    },
    "status_done": {
        "zh": "翻译完成，已复制到剪贴板。直接按 Ctrl+V 粘贴。",
        "en": "Translation done, copied to the clipboard. Press Ctrl+V to paste.",
    },
    "status_setup_incomplete": {
        "zh": "请先完成设置：选择服务商、填写 API Key，并设置快捷键。",
        "en": "Please finish setup first: choose a provider, enter your API key, and set a hotkey.",
    },
    "status_hotkey_failed": {
        "zh": "快捷键监听启动失败（{error}）。仍可用“立即翻译”按钮，或用 GNOME 快捷键绑定 --translate-once。",
        "en": "Hotkey listener failed to start ({error}). You can still use the Translate button, or bind --translate-once to a GNOME shortcut.",
    },
    "status_settings_saved": {
        "zh": "设置已保存。快捷键：{hotkeys}，选中文字后按它即可翻译。",
        "en": "Settings saved. Hotkey: {hotkeys}. Select text and press it to translate.",
    },
    "status_key_saved": {
        "zh": "API Key 已保存。选中文字后按快捷键即可翻译。",
        "en": "API key saved. Select text and press a hotkey to translate.",
    },
    "btn_translate": {
        "zh": "立即翻译",
        "en": "Translate now",
    },
    "btn_settings": {
        "zh": "设置…",
        "en": "Settings…",
    },
    "btn_quit": {
        "zh": "退出",
        "en": "Quit",
    },
    "btn_save": {
        "zh": "保存 (Save)",
        "en": "Save",
    },
    "btn_cancel": {
        "zh": "取消 (Cancel)",
        "en": "Cancel",
    },
    "btn_close": {
        "zh": "关闭 (Close)",
        "en": "Close",
    },
    "btn_capture": {
        "zh": "录制…",
        "en": "Record…",
    },
    "btn_capturing": {
        "zh": "请按下快捷键…（Esc 取消）",
        "en": "Press the hotkey… (Esc to cancel)",
    },
    "toast_done_title": {
        "zh": "✓ 翻译完成，已复制到剪贴板",
        "en": "✓ Translation done, copied to the clipboard",
    },
    "toast_failed_title": {
        "zh": "✕ 翻译失败",
        "en": "✕ Translation failed",
    },
    "label_original": {
        "zh": "原文：",
        "en": "Original:",
    },
    "label_translation": {
        "zh": "译文：",
        "en": "Translation:",
    },
    "label_last_translation": {
        "zh": "上次翻译：",
        "en": "Last translation:",
    },
    "err_empty": {
        "zh": "没有选中要翻译的文字 — 请先选中一段文字，再按快捷键。",
        "en": "No text selected to translate — please select some text first, then press a hotkey.",
    },
    "err_no_provider": {
        "zh": "还没有设置服务商地址，请先在设置里选择服务商。",
        "en": "No provider address set yet. Please choose a provider in Settings.",
    },
    "err_no_key": {
        "zh": "还没有设置 API Key，请先在设置里选择服务商并填写 Key。",
        "en": "No API key set yet. Please choose a provider and enter your key in Settings.",
    },
    "err_no_hotkey": {
        "zh": "还没有设置快捷键，请先在设置里设置快捷键。",
        "en": "No hotkey set yet. Please set a hotkey in Settings.",
    },
    "err_hotkey_failed": {
        "zh": "快捷键启动失败，已保留原来的快捷键：{error}",
        "en": "Failed to start the hotkey, keeping the previous one: {error}",
    },
    "err_unrecognised_key": {
        "zh": "无法识别按键：{key}，请换一个组合键。",
        "en": "Unrecognised key: {key}. Please try another combination.",
    },
    "settings_title": {
        "zh": "ai-translator — 设置",
        "en": "ai-translator — Settings",
    },
    "settings_provider": {
        "zh": "服务商：",
        "en": "Provider:",
    },
    "settings_provider_hint": {
        "zh": "选择服务商会自动填写接口地址和默认模型；选“自定义”可自行填写。",
        "en": "Choosing a provider auto-fills the API address and default model; choose Custom to fill them in yourself.",
    },
    "settings_key": {
        "zh": "API Key：",
        "en": "API Key:",
    },
    "settings_key_hint": {
        "zh": "留空表示保持原来的 Key 不变。Key 只保存在本机 config.json（仅自己可读）。环境变量 DEEPSEEK_API_KEY 仅对 DeepSeek 生效，优先级最高。",
        "en": "Leave blank to keep the current key. The key is only saved in the local config.json (owner-only). The DEEPSEEK_API_KEY environment variable only applies to DeepSeek and takes precedence.",
    },
    "settings_model": {
        "zh": "模型：",
        "en": "Model:",
    },
    "settings_base_url": {
        "zh": "接口地址：",
        "en": "API base URL:",
    },
    "settings_target": {
        "zh": "目标语言：",
        "en": "Target language:",
    },
    "settings_language": {
        "zh": "界面语言：",
        "en": "UI language:",
    },
    "settings_language_hint": {
        "zh": "“跟随系统”会每次启动时按系统语言自动选择（中文系统用中文，其他用英文）。",
        "en": "“Follow system” picks the language from the system locale on every launch (Chinese on Chinese systems, English otherwise).",
    },
    "settings_hotkey": {
        "zh": "快捷键（必填）：",
        "en": "Hotkey (required):",
    },
    "settings_hotkey_hint": {
        "zh": "格式：一个修饰键 + 一个主键。修饰键：ctrl / shift / alt / super；主键：字母、数字、空格、F1–F12 等。请自己设定一个不常用的组合键；如果按了没反应，很可能是被输入法或其他软件占用了，换一个组合键即可。",
        "en": "Format: one modifier key + one main key. Modifiers: ctrl / shift / alt / super; main key: letter, digit, space, F1–F12, etc. Set a combination of your own that you do not use elsewhere; if it does nothing when pressed, it is probably taken by an input method or another app — pick a different combination.",
    },
    "settings_key_title": {
        "zh": "ai-translator — 设置 API Key",
        "en": "ai-translator — Set API Key",
    },
    "settings_key_body": {
        "zh": "首次使用需要 API Key。\nKey 只保存在你本机的 ~/.config/ai-translator/config.json（仅自己可读），\n不会写进代码、也不会上传。\n请在设置里选择服务商后填写对应的 Key。",
        "en": "An API key is needed for first use.\nThe key is only saved in ~/.config/ai-translator/config.json on this machine (owner-only).\nIt is never written into the code or uploaded.\nChoose a provider in Settings first, then enter its key.",
    },
    "tab_provider": {
        "zh": "服务商",
        "en": "Provider",
    },
    "tab_hotkey": {
        "zh": "快捷键",
        "en": "Hotkey",
    },
    "tab_language": {
        "zh": "语言",
        "en": "Language",
    },
    "tab_appearance": {
        "zh": "外观",
        "en": "Appearance",
    },
    "settings_appearance": {
        "zh": "外观模式：",
        "en": "Appearance:",
    },
    "settings_appearance_hint": {
        "zh": "“跟随系统”按系统浅色 / 深色自动切换；也可固定浅色或深色。",
        "en": "“Follow system” switches between light and dark with the system; you can also pin Light or Dark.",
    },
    "appearance_system": {
        "zh": "跟随系统",
        "en": "Follow system",
    },
    "appearance_light": {
        "zh": "浅色",
        "en": "Light",
    },
    "appearance_dark": {
        "zh": "深色",
        "en": "Dark",
    },
    "already_running": {
        "zh": "ai-translator 已在运行，无需重复启动。",
        "en": "ai-translator is already running.",
    },
    "label_history": {
        "zh": "翻译记录（点一条可复制译文）：",
        "en": "History (click an entry to copy its translation):",
    },
    "history_empty": {
        "zh": "暂无翻译记录。",
        "en": "No history yet.",
    },
    "history_copied": {
        "zh": "已复制该条译文到剪贴板。",
        "en": "Copied that translation to the clipboard.",
    },
    "btn_clear_history": {
        "zh": "清空记录",
        "en": "Clear history",
    },
    "btn_show": {
        "zh": "显示主窗口",
        "en": "Show main window",
    },
    "settings_style": {
        "zh": "翻译风格：",
        "en": "Translation style:",
    },
    "settings_style_hint": {
        "zh": "默认简洁（Concise）；正式适合商务、公文，口语适合日常聊天。",
        "en": "Default is Concise; Formal suits business and official text, Casual suits everyday chat.",
    },
    "settings_autostart": {
        "zh": "开机自启（Start on login）",
        "en": "Start on login",
    },
    "settings_autostart_hint": {
        "zh": "勾选后登录系统时自动启动本软件（默认关闭）。",
        "en": "When checked, the app starts automatically when you log in (off by default).",
    },
    "err_autostart_failed": {
        "zh": "开机自启设置失败，其他设置已保存。",
        "en": "Could not change the start-on-login setting; the other settings were saved.",
    },
    "status_minimised_to_tray": {
        "zh": "已最小化到托盘，点托盘图标可恢复主窗口。",
        "en": "Minimised to the tray — click the tray icon to show the main window again.",
    },
    "toast_copied_note": {
        "zh": "已放入剪贴板，直接按 Ctrl+V 粘贴即可。",
        "en": "Copied to the clipboard — press Ctrl+V to paste.",
    },
}

_override: str | None = None


def detect_system_language() -> str:
    """Detect the system language: "zh" for zh_* locales, else "en"."""
    for var in ("LC_ALL", "LANG", "LANGUAGE"):
        value = os.environ.get(var, "")
        if value:
            lang = value.split(".")[0].split(":")[0].strip().lower()
            if lang.startswith("zh"):
                return "zh"
            if lang:
                return "en"
    try:
        loc = locale.getlocale()[0] or ""
    except Exception:
        loc = ""
    if loc.lower().startswith("zh"):
        return "zh"
    return "en"


def resolve_language(setting: str | None) -> str:
    """Resolve a stored setting ("auto" / "zh" / "en") to "zh" or "en"."""
    if setting in ("zh", "en"):
        return setting
    return detect_system_language()


def set_language(language: str) -> None:
    """Set the explicit UI language override ("zh" or "en")."""
    global _override
    _override = "zh" if language == "zh" else "en"


def get_language() -> str:
    """Current UI language: the explicit override, else the system locale."""
    if _override in ("zh", "en"):
        return _override
    return detect_system_language()


def t(key: str, **kwargs) -> str:
    """Translate *key* into the current UI language (fallback: Chinese, then key)."""
    table = _STRINGS.get(key, {})
    text = table.get(get_language()) or table.get("zh") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def available_keys() -> list[str]:
    return sorted(_STRINGS)
