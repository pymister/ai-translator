"""v1.2.0 tests — need no real API key (mocked HTTP).

CustomTkinter tests need a display: they are skipped when no
display is available (plain headless run) and run under
``xvfb-run``. The vendored CustomTkinter in ``vendor/`` is on
sys.path so the GUI tests work without installing anything.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_translator.autostart import (  # noqa: E402
    _linux_desktop_content,
    _macos_plist_content,
    is_autostart_enabled,
    set_autostart,
)
from ai_translator.clipboard import InMemoryClipboard, get_text_to_translate  # noqa: E402
from ai_translator.config import Config, load_config, save_config  # noqa: E402
from ai_translator.history import (  # noqa: E402
    MAX_HISTORY_ENTRIES,
    add_history_entry,
    clear_history,
    load_history,
)
from ai_translator.hotkey import (  # noqa: E402
    HotkeyListener,
    display_hotkey,
    is_valid_hotkey,
    normalize_hotkey,
    to_pynput_hotkey,
    validate_hotkey,
)
from ai_translator.i18n import detect_system_language, resolve_language, t  # noqa: E402
from ai_translator.providers import PROVIDERS, TARGET_LANGUAGES  # noqa: E402
from ai_translator.single_instance import SingleInstanceLock, is_already_running  # noqa: E402
from ai_translator.translator import (  # noqa: E402
    TranslatorError,
    build_messages,
    build_system_prompt,
    chat_completions_url,
    translate,
)


def _tk_root():
    """Return a CustomTkinter root, or None when no display is available."""
    try:
        import customtkinter as ctk

        root = ctk.CTk()
        root.withdraw()
        return root
    except Exception:
        return None


_probe_root = _tk_root()
HAS_DISPLAY = _probe_root is not None
if _probe_root is not None:
    try:
        _probe_root.destroy()
    except Exception:
        pass


def fake_request(expected_text="你好"):
    def _request(payload):
        assert payload["model"] == "deepseek-chat"
        assert payload["messages"][1]["content"] == expected_text
        assert "ONLY" in payload["messages"][0]["content"]
        return {"choices": [{"message": {"content": "Hello"}}]}

    return _request


class TestTranslator(unittest.TestCase):
    def test_prompt_asks_for_only_translation(self):
        messages = build_messages("你好，世界")
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("ONLY", messages[0]["content"])
        self.assertIn("no explanation", messages[0]["content"].lower())
        self.assertIn("English", messages[0]["content"])
        self.assertEqual(messages[1], {"role": "user", "content": "你好，世界"})

    def test_prompt_uses_target_language(self):
        messages = build_messages("你好", target_language="Japanese")
        self.assertIn("Japanese", messages[0]["content"])
        self.assertNotIn("English", messages[0]["content"])
        messages_zh = build_messages("Hello", target_language="Chinese Simplified")
        self.assertIn("Chinese Simplified", messages_zh[0]["content"])

    def test_prompt_auto_detects_source_language(self):
        # v1.2.0: the prompt must never assume Chinese source text.
        prompt = build_system_prompt("English")
        self.assertIn("detect the source language", prompt)
        self.assertNotIn("Chinese text", prompt)
        self.assertIn("already in English", prompt)
        self.assertIn("return it as-is", prompt)

    def test_prompt_includes_translation_style(self):
        self.assertIn("concise", build_system_prompt("English", "concise").lower())
        self.assertIn("shortest natural wording",
                      build_system_prompt("English", "concise"))
        self.assertIn("formal, polite",
                      build_system_prompt("English", "formal"))
        self.assertIn("casual, conversational",
                      build_system_prompt("English", "casual"))
        # Unknown style falls back to the concise default.
        self.assertIn("shortest natural wording",
                      build_system_prompt("English", "bogus"))

    def test_translate_with_mocked_http(self):
        self.assertEqual(translate("你好", "sk-test", request_fn=fake_request()), "Hello")

    def test_translate_passes_target_language_and_style_to_payload(self):
        seen = {}

        def _request(payload):
            seen["system"] = payload["messages"][0]["content"]
            return {"choices": [{"message": {"content": "こんにちは"}}]}

        self.assertEqual(
            translate("你好", "sk-test", target_language="Japanese",
                      style="formal", request_fn=_request),
            "こんにちは")
        self.assertIn("Japanese", seen["system"])
        self.assertIn("formal, polite", seen["system"])

    def test_empty_clipboard_text(self):
        with self.assertRaises(TranslatorError):
            translate("   ", "sk-test", request_fn=fake_request())

    def test_missing_api_key(self):
        with self.assertRaises(TranslatorError) as ctx:
            translate("你好", "", request_fn=fake_request())
        self.assertIn("api key", str(ctx.exception).lower())

    def test_api_error_propagates_as_translator_error(self):
        def bad_request(payload):
            raise TranslatorError("API error 401: bad key")

        with self.assertRaises(TranslatorError):
            translate("你好", "sk-bad", request_fn=bad_request)

    def test_chat_completions_url_normalisation(self):
        cases = {
            "https://api.deepseek.com": "https://api.deepseek.com/v1/chat/completions",
            "https://api.deepseek.com/v1": "https://api.deepseek.com/v1/chat/completions",
            "https://api.openai.com": "https://api.openai.com/v1/chat/completions",
            "https://dashscope.aliyuncs.com/compatible-mode/v1":
                "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            "https://api.moonshot.cn/v1": "https://api.moonshot.cn/v1/chat/completions",
            "https://open.bigmodel.cn/api/paas/v4":
                "https://open.bigmodel.cn/api/paas/v4/chat/completions",
            "https://generativelanguage.googleapis.com/v1beta/openai/":
                "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            "https://api.deepseek.com/v1/chat/completions":
                "https://api.deepseek.com/v1/chat/completions",
        }
        for base, expected in cases.items():
            self.assertEqual(chat_completions_url(base), expected, base)


class TestProviders(unittest.TestCase):
    def test_provider_defaults_are_as_specified(self):
        expected = {
            "deepseek": ("https://api.deepseek.com/v1", "deepseek-chat"),
            "openai": ("https://api.openai.com", "gpt-4o-mini"),
            "qwen": ("https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-turbo"),
            "moonshot": ("https://api.moonshot.cn/v1", "kimi-k3"),
            "zhipu": ("https://open.bigmodel.cn/api/paas/v4", "glm-4-flash"),
            "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/",
                       "gemini-2.0-flash"),
        }
        for pid, (base_url, model) in expected.items():
            self.assertEqual(PROVIDERS[pid]["base_url"], base_url, pid)
            self.assertEqual(PROVIDERS[pid]["model"], model, pid)
        self.assertEqual(PROVIDERS["custom"]["base_url"], "")
        self.assertEqual(PROVIDERS["custom"]["model"], "")

    def test_target_languages_cover_the_required_set(self):
        values = [value for value, _label in TARGET_LANGUAGES]
        for required in ("English", "Japanese", "Korean", "French", "German",
                         "Spanish", "Russian", "Portuguese", "Italian",
                         "Arabic", "Chinese Simplified"):
            self.assertIn(required, values)


class TestI18n(unittest.TestCase):
    def test_every_key_present_in_both_languages(self):
        from ai_translator.i18n import _STRINGS

        for key, table in _STRINGS.items():
            self.assertIn("zh", table, key)
            self.assertIn("en", table, key)
            self.assertTrue(table["zh"].strip(), key)
            self.assertTrue(table["en"].strip(), key)

    def test_detect_system_language_from_env(self):
        old = {var: os.environ.get(var) for var in ("LC_ALL", "LANG", "LANGUAGE")}
        try:
            for var in old:
                os.environ.pop(var, None)
            os.environ["LANG"] = "zh_CN.UTF-8"
            self.assertEqual(detect_system_language(), "zh")
            os.environ["LANG"] = "en_US.UTF-8"
            self.assertEqual(detect_system_language(), "en")
            os.environ["LANG"] = "C"
            self.assertEqual(detect_system_language(), "en")
        finally:
            for var, value in old.items():
                if value is None:
                    os.environ.pop(var, None)
                else:
                    os.environ[var] = value

    def test_resolve_language(self):
        self.assertEqual(resolve_language("zh"), "zh")
        self.assertEqual(resolve_language("en"), "en")
        self.assertIn(resolve_language("auto"), ("zh", "en"))
        self.assertIn(resolve_language(None), ("zh", "en"))
        self.assertIn(resolve_language("bogus"), ("zh", "en"))

    def test_t_returns_a_string_for_every_key(self):
        from ai_translator.i18n import _STRINGS, set_language

        for lang in ("zh", "en"):
            set_language(lang)
            for key in _STRINGS:
                self.assertTrue(t(key), key)
        set_language("en")

    def test_no_default_hotkey_example_in_ui_strings(self):
        # The UI must never suggest a specific hotkey combination.
        # (The banned combinations are built by concatenation so this
        # test file itself contains no literal example of them.)
        from ai_translator.i18n import _STRINGS

        banned = ["al" + "t+1", "al" + "t+2", "al" + "t + 1", "al" + "t + 2"]
        for key, table in _STRINGS.items():
            for lang, text in table.items():
                for bad in banned:
                    self.assertNotIn(bad, text.lower(), f"{key}/{lang}")


class TestClipboardRoundTrip(unittest.TestCase):
    def test_clipboard_round_trip(self):
        clip = InMemoryClipboard()
        clip.set_text("你好")
        self.assertEqual(clip.get_text(), "你好")
        result = translate(clip.get_text(), "sk-test", request_fn=fake_request())
        clip.set_text(result)
        self.assertEqual(clip.get_text(), "Hello")

    def test_get_text_to_translate_without_auto_copy(self):
        clip = InMemoryClipboard("你好")
        self.assertEqual(get_text_to_translate(clip, auto_copy=False), "你好")
        self.assertEqual(get_text_to_translate(InMemoryClipboard(""), auto_copy=False), "")

    def test_get_text_to_translate_falls_back_to_clipboard(self):
        # Headless: pynput Ctrl+C cannot copy a selection, so the
        # helper must fall back to what is already in the clipboard.
        clip = InMemoryClipboard("你好")
        self.assertEqual(get_text_to_translate(clip, auto_copy=True), "你好")
        self.assertEqual(get_text_to_translate(InMemoryClipboard(""), auto_copy=True), "")


class TestHotkeys(unittest.TestCase):
    def test_no_default_hotkey(self):
        # v1.2.0: one hotkey, no default; empty means "not set".
        cfg = Config()
        self.assertEqual(cfg.hotkey, "")
        self.assertFalse(hasattr(cfg, "secondary_hotkey"))
        self.assertIsNone(cfg.effective_hotkey())
        self.assertFalse(cfg.has_hotkey())
        self.assertFalse(cfg.is_setup_complete())
        self.assertEqual(display_hotkey(""), "未设置")

    def test_listener_uses_configured_hotkey(self):
        listener = HotkeyListener("ctrl+alt+t", lambda: None)
        self.assertEqual(listener.hotkey, "ctrl+alt+t")
        self.assertEqual(to_pynput_hotkey("ctrl+alt+t"), "<ctrl>+<alt>+t")

    def test_old_hotkey_formats_still_parse(self):
        self.assertEqual(to_pynput_hotkey("ctrl+shift+e"), "<ctrl>+<shift>+e")
        self.assertEqual(to_pynput_hotkey("ctrl+space"), "<ctrl>+<space>")
        self.assertEqual(normalize_hotkey("Ctrl+Shift+Space"), "ctrl+shift+space")

    def test_invalid_hotkeys_raise(self):
        for bad in ("", "ctrl", "shift", "e", "ctrl+shift", "foo",
                    "ctrl+ctrl+e", "ctrl+e+t", "ctrl+f13", "ctrl+shift+space+enter"):
            with self.assertRaises(ValueError, msg=bad):
                validate_hotkey(bad)
            self.assertFalse(is_valid_hotkey(bad))

    def test_valid_hotkeys(self):
        for good in ("ctrl+space", "ctrl+alt+t",
                     "ctrl+shift+e", "alt+space", "ctrl+f5", "super+t"):
            self.assertTrue(is_valid_hotkey(good), good)

    def test_restart_rejects_invalid_and_keeps_old(self):
        listener = HotkeyListener("ctrl+alt+t", lambda: None)

        class FakeListener:
            def stop(self):
                pass

        fake = FakeListener()
        listener._listener = fake
        with self.assertRaises(ValueError):
            listener.restart("foo")
        self.assertEqual(listener.hotkey, "ctrl+alt+t")
        self.assertIs(listener._listener, fake)
        # Same hotkey: no-op, old listener untouched.
        self.assertEqual(listener.restart("ctrl+alt+t"), "ctrl+alt+t")
        self.assertIs(listener._listener, fake)


class TestConfig(unittest.TestCase):
    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            save_config(Config(api_key="sk-test", provider="qwen",
                               model="qwen-turbo",
                               base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
                               target_language="Japanese", ui_language="en",
                               hotkey="ctrl+alt+t", translation_style="formal",
                               autostart=True, appearance_mode="dark"), path)
            loaded = load_config(path)
            self.assertEqual(loaded.api_key, "sk-test")
            self.assertEqual(loaded.provider, "qwen")
            self.assertEqual(loaded.model, "qwen-turbo")
            self.assertEqual(loaded.target_language, "Japanese")
            self.assertEqual(loaded.ui_language, "en")
            self.assertEqual(loaded.hotkey, "ctrl+alt+t")
            self.assertEqual(loaded.translation_style, "formal")
            self.assertTrue(loaded.autostart)
            self.assertEqual(loaded.appearance_mode, "dark")
            self.assertEqual(oct(path.stat().st_mode & 0o777), "0o600")

    def test_defaults_are_deepseek_english_concise_and_no_hotkey(self):
        cfg = Config()
        self.assertEqual(cfg.provider, "deepseek")
        self.assertEqual(cfg.model, "deepseek-chat")
        self.assertEqual(cfg.target_language, "English")
        self.assertEqual(cfg.ui_language, "auto")
        self.assertEqual(cfg.hotkey, "")
        self.assertEqual(cfg.translation_style, "concise")
        self.assertFalse(cfg.autostart)
        self.assertEqual(cfg.appearance_mode, "system")

    def test_old_config_with_secondary_hotkey_is_tolerated(self):
        # v1.1.0 files still contain secondary_hotkey; it is ignored.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                '{"api_key": "sk-test", "hotkey": "ctrl+shift+e", '
                '"secondary_hotkey": "ctrl+alt+y"}', encoding="utf-8")
            loaded = load_config(path)
            self.assertEqual(loaded.hotkey, "ctrl+shift+e")
            self.assertFalse(hasattr(loaded, "secondary_hotkey"))
            import json

            # Saving drops the old secondary_hotkey key from the file.
            save_config(loaded, path)
            self.assertNotIn("secondary_hotkey", json.loads(path.read_text()))

    def test_invalid_config_hotkey_becomes_unset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text('{"api_key": "sk-test", "hotkey": "foo"}', encoding="utf-8")
            loaded = load_config(path)
            self.assertEqual(loaded.hotkey, "")

    def test_provider_defaults_fill_missing_model_and_base_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text('{"api_key": "sk-test", "provider": "gemini"}', encoding="utf-8")
            loaded = load_config(path)
            self.assertEqual(loaded.base_url, "https://generativelanguage.googleapis.com/v1beta/openai/")
            self.assertEqual(loaded.model, "gemini-2.0-flash")

    def test_env_key_only_for_deepseek(self):
        os.environ["DEEPSEEK_API_KEY"] = "sk-env"
        try:
            self.assertEqual(Config(api_key="sk-file", provider="deepseek").effective_api_key(), "sk-env")
            self.assertEqual(Config(api_key="sk-file", provider="openai").effective_api_key(), "sk-file")
        finally:
            del os.environ["DEEPSEEK_API_KEY"]

    def test_apply_provider(self):
        cfg = Config()
        cfg.apply_provider("openai")
        self.assertEqual(cfg.base_url, "https://api.openai.com")
        self.assertEqual(cfg.model, "gpt-4o-mini")
        cfg.apply_provider("custom")
        self.assertEqual(cfg.provider, "custom")


class TestSingleInstance(unittest.TestCase):
    def test_second_lock_on_same_port_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock_path = Path(tmp) / "instance.lock"
            lock1 = SingleInstanceLock(lock_path, port=47931)
            lock2 = SingleInstanceLock(lock_path, port=47931)
            self.assertTrue(lock1.acquire())
            self.assertTrue(is_already_running(lock_path, port=47931))
            self.assertFalse(lock2.acquire())
            lock1.release()
            self.assertFalse(is_already_running(lock_path, port=47931))
            self.assertTrue(lock2.acquire())
            lock2.release()

    def test_stale_pid_file_does_not_block(self):
        # A lock file left by a crashed instance (dead PID, no socket
        # held) must not block a relaunch.
        with tempfile.TemporaryDirectory() as tmp:
            lock_path = Path(tmp) / "instance.lock"
            lock_path.write_text("999999", encoding="utf-8")
            lock = SingleInstanceLock(lock_path, port=47932)
            self.assertTrue(lock.acquire())
            self.assertEqual(lock.holder_pid, os.getpid())
            lock.release()


class TestHistory(unittest.TestCase):
    def test_add_load_and_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.json"
            entries = add_history_entry("你好", "Hello", path)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].translation, "Hello")
            self.assertTrue(entries[0].time)
            add_history_entry("谢谢", "Thank you", path)
            loaded = load_history(path)
            self.assertEqual(len(loaded), 2)
            self.assertEqual(loaded[0].original, "谢谢")  # newest first
            self.assertEqual(loaded[1].original, "你好")
            clear_history(path)
            self.assertEqual(load_history(path), [])
            self.assertFalse(path.exists())

    def test_history_is_capped_at_50(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.json"
            for i in range(55):
                add_history_entry(f"原文{i}", f"Translation {i}", path)
            loaded = load_history(path)
            self.assertEqual(len(loaded), MAX_HISTORY_ENTRIES)
            self.assertEqual(loaded[0].original, "原文54")
            self.assertEqual(loaded[-1].original, "原文5")

    def test_corrupt_history_loads_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.json"
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(load_history(path), [])


class TestAutostart(unittest.TestCase):
    def test_linux_desktop_file_content(self):
        content = _linux_desktop_content()
        self.assertIn("Exec=ai-translator", content)
        self.assertIn("[Desktop Entry]", content)

    def test_macos_plist_content(self):
        content = _macos_plist_content()
        self.assertIn("RunAtLoad", content)
        self.assertIn("com.ai-translator", content)

    def test_linux_autostart_toggle_with_tmp_home(self):
        old_home = os.environ.get("HOME")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["HOME"] = tmp
                self.assertFalse(is_autostart_enabled())
                self.assertTrue(set_autostart(True))
                self.assertTrue(is_autostart_enabled())
                desktop = Path(tmp) / ".config" / "autostart" / "ai-translator.desktop"
                self.assertTrue(desktop.exists())
                self.assertIn("Exec=ai-translator", desktop.read_text())
                self.assertTrue(set_autostart(False))
                self.assertFalse(is_autostart_enabled())
                self.assertFalse(desktop.exists())
        finally:
            if old_home is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = old_home


class TestTray(unittest.TestCase):
    def test_tray_start_returns_bool_and_is_inactive_without_backend(self):
        from ai_translator.tray import TrayIcon

        tray = TrayIcon(lambda: None, lambda: None, lambda: None)
        result = tray.start()
        self.assertIsInstance(result, bool)
        if not result:
            self.assertFalse(tray.is_active)
        tray.stop()


@unittest.skipUnless(HAS_DISPLAY, "no display available for CustomTkinter tests")
class TestTkToasts(unittest.TestCase):
    def setUp(self):
        import customtkinter as ctk

        self.root = ctk.CTk()
        self.root.withdraw()
        self.addCleanup(self._destroy_root)

    def _destroy_root(self):
        try:
            self.root.destroy()
        except Exception:
            pass

    def test_translation_toast_shows_both_texts(self):
        from ai_translator.popup import TOAST_AUTO_CLOSE_MS, TranslationPopup

        popup = TranslationPopup("你好，明天几点开会？", "Hello, what time is the meeting tomorrow?", self.root)
        try:
            self.assertIn("你好", popup.original_box.get("1.0", "end-1c"))
            self.assertIn("Hello", popup.translation_box.get("1.0", "end-1c"))
            self.assertEqual(popup.translation, "Hello, what time is the meeting tomorrow?")
            self.assertEqual(popup.original, "你好，明天几点开会？")
            popup.show()
            self.assertTrue(popup.winfo_exists())
        finally:
            popup.close()

    def test_error_toast_shows_message(self):
        from ai_translator.popup import ErrorPopup

        popup = ErrorPopup("没有选中要翻译的文字")
        try:
            self.assertIn("没有选中", popup.message_box.get("1.0", "end-1c"))
            popup.show()
            self.assertTrue(popup.winfo_exists())
        finally:
            popup.close()

    def test_toast_auto_close_is_short_and_non_blocking(self):
        from ai_translator.popup import TOAST_AUTO_CLOSE_MS

        # A toast is a glance, not a dialog: 3-4 s, and it must not
        # grab focus — it has no grab_set and no focus_force call.
        self.assertGreaterEqual(TOAST_AUTO_CLOSE_MS, 3000)
        self.assertLessEqual(TOAST_AUTO_CLOSE_MS, 4000)

    def test_settings_dialog_saves_all_fields(self):
        from ai_translator.config import Config
        from ai_translator.popup import SettingsDialog

        dialog = SettingsDialog(self.root, Config(api_key="sk-old"))
        try:
            dialog.key_edit.delete(0, "end")
            dialog.key_edit.insert(0, "sk-new")
            dialog.provider_combo.set("通义千问 Qwen")
            dialog._on_provider_change()
            self.assertEqual(dialog.base_url_edit.get(),
                             "https://dashscope.aliyuncs.com/compatible-mode/v1")
            self.assertEqual(dialog.model_edit.get(), "qwen-turbo")
            dialog.target_combo.set("日语 Japanese")
            dialog.style_combo.set("正式 Formal")
            dialog.appearance_segmented.set(dialog._appearance_labels["dark"])
            dialog.hotkey_edit.delete(0, "end")
            dialog.hotkey_edit.insert(0, "ctrl+alt+t")
            dialog._save()
            self.assertEqual(
                dialog._result,
                ("sk-new", "qwen", "https://dashscope.aliyuncs.com/compatible-mode/v1",
                 "qwen-turbo", "Japanese", "auto", "ctrl+alt+t", "formal", False, "dark"))
        finally:
            try:
                dialog.destroy()
            except Exception:
                pass

    def test_settings_dialog_rejects_missing_hotkey(self):
        from ai_translator.config import Config
        from ai_translator.popup import SettingsDialog

        dialog = SettingsDialog(self.root, Config(api_key="sk-old"))
        try:
            dialog.hotkey_edit.delete(0, "end")
            dialog.hotkey_edit.insert(0, "")
            dialog._save()
            self.assertIsNone(dialog._result)
            self.assertTrue(dialog.winfo_exists())
            self.assertTrue(dialog.error_label.cget("text"))
        finally:
            try:
                dialog.destroy()
            except Exception:
                pass

    def test_settings_dialog_rejects_invalid_hotkey(self):
        from ai_translator.config import Config
        from ai_translator.popup import SettingsDialog

        dialog = SettingsDialog(self.root, Config(api_key="sk-old"))
        try:
            dialog.hotkey_edit.delete(0, "end")
            dialog.hotkey_edit.insert(0, "foo")
            dialog._save()
            self.assertIsNone(dialog._result)
            self.assertTrue(dialog.winfo_exists())
            self.assertTrue(dialog.error_label.cget("text"))
        finally:
            try:
                dialog.destroy()
            except Exception:
                pass

    def test_api_key_dialog_returns_typed_key(self):
        from ai_translator.popup import ApiKeyDialog

        dialog = ApiKeyDialog(self.root)
        dialog.key_edit.insert(0, "sk-test-key")
        dialog._save()
        self.assertEqual(dialog._result, "sk-test-key")

    def test_tk_clipboard_round_trip(self):
        from ai_translator.clipboard import TkClipboard

        clip = TkClipboard(self.root)
        clip.set_text("你好")
        self.assertEqual(clip.get_text(), "你好")


class TestTranslateWorkerRegression(unittest.TestCase):
    """Regression test for the v0.3.1 crash (missing import in app.py)."""

    def test_app_module_imports_translate_and_translator_error(self):
        import ai_translator.app as app_mod
        import ai_translator.translator as translator_mod

        self.assertIs(app_mod.translate, translator_mod.translate)
        self.assertIs(app_mod.TranslatorError, translator_mod.TranslatorError)


@unittest.skipUnless(HAS_DISPLAY, "no display available for CustomTkinter tests")
class TestTranslateWorkerGui(unittest.TestCase):
    """Run _translate_worker with a mocked translate() under xvfb."""

    def setUp(self):
        from ai_translator.app import TranslatorApp
        from ai_translator.config import Config

        old_home = os.environ.get("HOME")
        self._old_home = old_home
        self._tmp_home = tempfile.TemporaryDirectory()
        os.environ["HOME"] = self._tmp_home.name
        self.app = TranslatorApp(Config(api_key="sk-test", hotkey="ctrl+alt+t"))
        self.addCleanup(self._destroy_app)

    def _destroy_app(self):
        try:
            self.app.root.destroy()
        except Exception:
            pass
        self._tmp_home.cleanup()
        if self._old_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = self._old_home

    def test_worker_success_enqueues_finished_event(self):
        import ai_translator.app as app_mod

        real = app_mod.translate
        app_mod.translate = lambda text, api_key, **kw: "Hello"
        try:
            self.app._translate_worker("你好")
        finally:
            app_mod.translate = real
        kind, payload = self.app._events.get_nowait()
        self.assertEqual(kind, "finished")
        self.assertEqual(payload, ("你好", "Hello"))
        self.assertTrue(self.app._events.empty())

    def test_worker_translator_error_enqueues_failed_not_name_error(self):
        import ai_translator.app as app_mod
        from ai_translator.translator import TranslatorError

        def bad_translate(text, api_key, **kw):
            raise TranslatorError("API error 401: bad key")

        real = app_mod.translate
        app_mod.translate = bad_translate
        try:
            self.app._translate_worker("你好")
        finally:
            app_mod.translate = real
        kind, payload = self.app._events.get_nowait()
        self.assertEqual(kind, "failed")
        self.assertIn("401", payload)
        self.assertNotIn("NameError", payload)
        self.assertTrue(self.app._events.empty())

    def test_worker_passes_target_language_and_style(self):
        import ai_translator.app as app_mod

        seen = {}

        def capturing_translate(text, api_key, **kw):
            seen.update(kw)
            return "こんにちは"

        real = app_mod.translate
        app_mod.translate = capturing_translate
        try:
            self.app.config.target_language = "Japanese"
            self.app.config.translation_style = "formal"
            self.app._translate_worker("你好")
        finally:
            app_mod.translate = real
        self.assertEqual(seen.get("target_language"), "Japanese")
        self.assertEqual(seen.get("style"), "formal")
        kind, payload = self.app._events.get_nowait()
        self.assertEqual(kind, "finished")

    def test_finished_event_adds_history_and_updates_list(self):
        self.app._events.put(("finished", ("你好", "Hello")))
        self.app._drain_events()
        self.assertEqual(len(self.app._history), 1)
        self.assertEqual(self.app._history[0].translation, "Hello")
        self.assertTrue(self.app.history_frame.winfo_children())
        self.app.clear_history()
        self.assertEqual(self.app._history, [])


class TestCliNoKey(unittest.TestCase):
    def test_translate_once_without_key_fails_cleanly(self):
        from ai_translator.cli import run_translate_once

        code = run_translate_once(Config(api_key=""))
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
