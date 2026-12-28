"""v1.2.0 GUI app (CustomTkinter): main window + non-blocking toast.

Runs on Ubuntu 24.04 (primary, .deb), Windows 10/11 and macOS 13+
(PyInstaller builds — see build-windows.* / build-macos.sh; those
builds have not been tested in this Linux VM).

UI (CustomTkinter 6.0.0, MIT, vendored in ``vendor/``): rounded
buttons, a modern colour scheme, light/dark mode following the
system (with a manual choice in Settings → Appearance), card-style
layout — translation result card on top, history list in the
middle, status bar at the bottom; Settings is a tabbed dialog
(Provider / Hotkey / Language / Appearance); toasts and errors
are rounded cards matching the theme.

Behaviour (same as the v1.1.0 plan, plus the v1.2.0 additions):

* One hotkey only, no default — the user sets a hotkey of their
  own in Settings (first run prompts for provider + API key +
  hotkey). No example combination is suggested anywhere.
* Single instance: a second launch shows a short "already
  running" message and exits (enforced in main.py).
* One-step translate: the hotkey (or the button) first copies the
  currently selected text automatically (simulated Ctrl+C, or
  Cmd+C on macOS), so the user no longer presses Copy and then
  the hotkey.
* No blocking popup: results appear in a small toast that does not
  steal focus, is not always-on-top, and closes after ~3.5 s; the
  last translation is also shown in the main window.
* Provider dropdown (DeepSeek by default) and target-language
  dropdown in Settings; UI language (Auto / Chinese / English).
* Translation history: the last 50 translations are kept locally
  (``history.json`` next to the config file, never sent anywhere),
  listed in the main window; clicking an entry copies its
  translation back to the clipboard.
* Autostart: a "Start on login" checkbox in Settings (per-OS:
  Linux autostart .desktop, Windows registry Run key, macOS
  LaunchAgents plist). Default off.
* Source language is auto-detected by the model (the prompt no
  longer assumes Chinese); text already in the target language
  is returned as-is.
* Translation style (Concise by default, Formal, Casual) in
  Settings, included in the translation prompt.
* System-tray icon (Linux: Ayatana AppIndicator; Windows/macOS:
  pystray when installed) with Show / Settings / Quit. Closing
  the main window minimises to the tray when a tray icon is
  active, and quits when there is none.

Threading: pynput calls back on its own thread and the translation
runs in a worker thread. Tkinter is not thread-safe, so both paths
only put events into a queue; the GUI thread drains the queue with
``root.after`` and does all Tk / clipboard work there. Tray menu
callbacks are routed through the same queue for the same reason.
"""

from __future__ import annotations

import queue
import threading

import tkinter as tk

import customtkinter as ctk

from .autostart import set_autostart
from .clipboard import TkClipboard, get_text_to_translate
from .config import Config, load_config, save_config
from .history import add_history_entry, clear_history, load_history
from .hotkey import HotkeyListener, display_hotkey
from .i18n import set_language, t
from .popup import ApiKeyDialog, ErrorPopup, SettingsDialog, TranslationPopup
from .translator import TranslatorError, translate
from .tray import TrayIcon

_APPEARANCE_MAP = {"system": "System", "light": "Light", "dark": "Dark"}


def hotkey_display_text(config: Config) -> str:
    """The configured hotkey, or 'No hotkey set'."""
    hotkey = config.effective_hotkey()
    if hotkey is None:
        return t("hotkey_not_set")
    return display_hotkey(hotkey)


# Backwards-compatible name (v1.1 code used hotkeys_display_text).
hotkeys_display_text = hotkey_display_text


class TranslatorApp:
    """Main window + hotkey listener + toast + history + tray."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or load_config()
        set_language(self.config.effective_ui_language())
        ctk.set_appearance_mode(
            _APPEARANCE_MAP.get(self.config.effective_appearance_mode(), "System"))
        ctk.set_default_color_theme("blue")
        self.root = ctk.CTk()
        self.root.title(f"{t('app_title')} v1.2.0")
        self.root.geometry("560x720")
        self.clipboard = TkClipboard(self.root)
        self._events: queue.Queue = queue.Queue()
        self._toast = None
        self._busy = False
        self._listener: HotkeyListener | None = None
        self._tray: TrayIcon | None = None
        self._history = load_history()

        # -- result card (top) ----------------------------------------
        card = ctk.CTkFrame(self.root, corner_radius=14)
        card.pack(fill="x", padx=14, pady=(14, 8))
        self.title_label = ctk.CTkLabel(card, text=t("app_heading"),
                                        font=("TkDefaultFont", 18, "bold"))
        self.title_label.pack(anchor="w", padx=14, pady=(12, 2))
        self.usage_label = ctk.CTkLabel(card, text=t("app_usage"), wraplength=500)
        self.usage_label.pack(anchor="w", padx=14)
        self.hotkey_label = ctk.CTkLabel(
            card, text=t("hotkey_label", hotkeys=hotkey_display_text(self.config)),
            font=("TkDefaultFont", 13, "bold"),
        )
        self.hotkey_label.pack(anchor="w", padx=14, pady=(6, 4))
        self.status_label = ctk.CTkLabel(card, text=t("status_waiting"), wraplength=500)
        self.status_label.pack(anchor="w", padx=14, pady=(0, 8))

        self.last_label = ctk.CTkLabel(card, text=t("label_last_translation"),
                                       font=("TkDefaultFont", 12, "bold"))
        self.last_label.pack(anchor="w", padx=14)
        self.original_box = ctk.CTkTextbox(card, wrap="word", height=64,
                                           font=("TkDefaultFont", 12))
        self.original_box.configure(state="disabled")
        self.original_box.pack(fill="x", padx=14, pady=(2, 4))
        self.translation_box = ctk.CTkTextbox(card, wrap="word", height=64,
                                              font=("TkDefaultFont", 12, "bold"))
        self.translation_box.configure(state="disabled")
        self.translation_box.pack(fill="x", padx=14, pady=(2, 12))

        # -- action buttons ---------------------------------------------
        buttons = ctk.CTkFrame(self.root, fg_color="transparent")
        buttons.pack(fill="x", padx=14, pady=(0, 8))
        self.translate_button = ctk.CTkButton(buttons, text=t("btn_translate"),
                                              corner_radius=12, command=self.translate_now)
        self.translate_button.pack(fill="x", pady=3)
        self.key_button = ctk.CTkButton(buttons, text=t("btn_settings"),
                                        corner_radius=12, command=self.open_settings)
        self.key_button.pack(fill="x", pady=3)
        self.quit_button = ctk.CTkButton(buttons, text=t("btn_quit"),
                                         corner_radius=12, command=self.quit,
                                         fg_color="transparent", border_width=1)
        self.quit_button.pack(fill="x", pady=3)

        # -- history card (middle) ---------------------------------------
        history_card = ctk.CTkFrame(self.root, corner_radius=14)
        history_card.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        self.history_label = ctk.CTkLabel(history_card, text=t("label_history"),
                                          font=("TkDefaultFont", 12, "bold"))
        self.history_label.pack(anchor="w", padx=14, pady=(10, 4))
        self.history_frame = ctk.CTkScrollableFrame(history_card, fg_color="transparent")
        self.history_frame.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        self.clear_history_button = ctk.CTkButton(history_card, text=t("btn_clear_history"),
                                                  corner_radius=12, command=self.clear_history,
                                                  fg_color="transparent", border_width=1)
        self.clear_history_button.pack(fill="x", padx=14, pady=(0, 10))
        self._refresh_history_list()

        # -- status bar (bottom) ------------------------------------------
        self.status_bar = ctk.CTkLabel(self.root, text=t("status_waiting"),
                                       wraplength=520)
        self.status_bar.pack(fill="x", padx=14, pady=(0, 10))

        self._start_listener()
        self._start_tray()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(200, self._drain_events)
        if not self.config.is_setup_complete():
            # First run (or missing key/hotkey): prompt for provider,
            # API key and a hotkey before translating.
            self.root.after(300, self.open_settings)

    # -- hotkey listener -------------------------------------------------
    def _start_listener(self) -> None:
        hotkey = self.config.effective_hotkey()
        if hotkey is None:
            self._listener = None
            self._set_status(t("err_no_hotkey"))
            return
        try:
            self._listener = HotkeyListener(
                hotkey, lambda: self._events.put(("hotkey", None)))
            self._listener.start()
        except Exception as exc:  # hotkey unavailable (e.g. Wayland): app still works
            self._listener = None
            self._set_status(t("status_hotkey_failed", error=exc))

    # -- tray -------------------------------------------------------------
    def _start_tray(self) -> None:
        tray = TrayIcon(
            on_show=lambda: self._events.put(("show", None)),
            on_settings=lambda: self._events.put(("settings", None)),
            on_quit=lambda: self._events.put(("quit", None)),
        )
        if tray.start():
            self._tray = tray
        else:
            self._tray = None

    def _on_close(self) -> None:
        """Close button: minimise to tray when a tray icon is active,
        otherwise quit the app."""
        if self._tray is not None and self._tray.is_active:
            self.root.withdraw()
            self._set_status(t("status_minimised_to_tray"))
        else:
            self.quit()

    def _show_window(self) -> None:
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_set()
        except Exception:
            pass

    def quit(self) -> None:
        """Stop the hotkey listener and tray icon, then exit."""
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None
        if self._tray is not None:
            try:
                self._tray.stop()
            except Exception:
                pass
            self._tray = None
        try:
            self.root.destroy()
        except Exception:
            pass

    # -- history ----------------------------------------------------------
    def _refresh_history_list(self) -> None:
        try:
            for child in self.history_frame.winfo_children():
                child.destroy()
            if not self._history:
                ctk.CTkLabel(self.history_frame, text=t("history_empty")).pack(
                    anchor="w", padx=6, pady=4)
            else:
                for entry in self._history:
                    ctk.CTkButton(
                        self.history_frame, text=entry.display(),
                        fg_color="transparent", anchor="w",
                        command=lambda e=entry: self._copy_history_entry(e),
                    ).pack(fill="x", padx=4, pady=2)
        except Exception:
            pass

    def _copy_history_entry(self, entry) -> None:
        try:
            self.clipboard.set_text(entry.translation)
        except Exception:
            pass
        self._set_status(t("history_copied"))

    def clear_history(self) -> None:
        clear_history()
        self._history = []
        self._refresh_history_list()

    # -- status / toast (GUI thread only) --------------------------------
    def _set_status(self, text: str) -> None:
        try:
            self.status_label.configure(text=text)
        except Exception:
            pass
        try:
            self.status_bar.configure(text=text)
        except Exception:
            pass

    def _set_last_translation(self, original: str, translation: str) -> None:
        for box, text in ((self.original_box, original),
                          (self.translation_box, translation)):
            try:
                box.configure(state="normal")
                box.delete("1.0", "end")
                box.insert("1.0", text)
                box.configure(state="disabled")
            except Exception:
                pass

    def _refresh_labels(self) -> None:
        try:
            self.root.title(f"{t('app_title')} v1.2.0")
            self.title_label.configure(text=t("app_heading"))
            self.usage_label.configure(text=t("app_usage"))
            self.hotkey_label.configure(
                text=t("hotkey_label", hotkeys=hotkey_display_text(self.config)))
            self.last_label.configure(text=t("label_last_translation"))
            self.translate_button.configure(text=t("btn_translate"))
            self.key_button.configure(text=t("btn_settings"))
            self.quit_button.configure(text=t("btn_quit"))
            self.history_label.configure(text=t("label_history"))
            self.clear_history_button.configure(text=t("btn_clear_history"))
        except Exception:
            pass

    def _show_toast(self, toast) -> None:
        if self._toast is not None:
            try:
                self._toast.close()
            except Exception:
                pass
        self._toast = toast
        toast.show()

    def _show_error(self, message: str) -> None:
        self._set_status(message)
        self._show_toast(ErrorPopup(message, self.root))

    # -- actions ----------------------------------------------------------
    def open_settings(self) -> bool:
        """Open Settings; on save, apply provider/key/hotkey/language.

        On any failure the previous working hotkey is kept and the
        new values are not saved.
        """
        dialog = SettingsDialog(self.root, self.config)
        result = dialog.settings()
        if result is None:
            return False
        # v1.2 returns a 10-tuple; accept the older shapes too.
        if len(result) == 10:
            (key, provider, base_url, model, target_language,
             ui_language, hotkey, style, autostart, appearance_mode) = result
        elif len(result) == 9:
            (key, provider, base_url, model, target_language,
             ui_language, hotkey, style, autostart) = result
            appearance_mode = self.config.effective_appearance_mode()
        elif len(result) == 7:
            (key, provider, base_url, model, target_language,
             ui_language, hotkey) = result
            style = self.config.effective_translation_style()
            autostart = self.config.autostart
            appearance_mode = self.config.effective_appearance_mode()
        else:
            return False
        old_key = self.config.api_key
        old_provider, old_base, old_model = (self.config.provider,
                                             self.config.base_url, self.config.model)
        old_target, old_lang = (self.config.target_language, self.config.ui_language)
        old_style, old_autostart = (self.config.translation_style, self.config.autostart)
        old_appearance = self.config.effective_appearance_mode()
        old_hotkey = self.config.effective_hotkey()
        if key is not None:
            self.config.api_key = key
        self.config.provider = provider
        self.config.base_url = base_url
        self.config.model = model
        self.config.target_language = target_language
        self.config.ui_language = ui_language
        self.config.translation_style = style
        self.config.autostart = autostart
        self.config.appearance_mode = appearance_mode
        # Restart the listener first; only save if the new one starts.
        try:
            if self._listener is None:
                if hotkey is not None:
                    self._listener = HotkeyListener(
                        hotkey, lambda: self._events.put(("hotkey", None)))
                    self._listener.start()
            else:
                self._listener.restart(hotkey)
        except Exception as exc:
            self.config.api_key = old_key
            self.config.provider, self.config.base_url, self.config.model = (
                old_provider, old_base, old_model)
            self.config.target_language, self.config.ui_language = old_target, old_lang
            self.config.translation_style, self.config.autostart = old_style, old_autostart
            self.config.appearance_mode = old_appearance
            self._show_error(t("err_hotkey_failed", error=exc))
            return False
        self.config.hotkey = hotkey if hotkey is not None else ""
        # Autostart is best-effort: a failure must not block saving.
        if autostart != old_autostart and not set_autostart(autostart):
            self._show_error(t("err_autostart_failed"))
        # Appearance applies immediately.
        try:
            ctk.set_appearance_mode(_APPEARANCE_MAP.get(appearance_mode, "System"))
        except Exception:
            pass
        save_config(self.config)
        set_language(self.config.effective_ui_language())
        self._refresh_labels()
        self._set_status(t("status_settings_saved",
                           hotkeys=hotkey_display_text(self.config)))
        return True

    def open_key_dialog(self) -> bool:
        """Backwards-compatible name: first-run setup is Settings now."""
        if self.config.effective_api_key():
            return self.open_settings()
        dialog = ApiKeyDialog(self.root)
        key = dialog.api_key()
        if key:
            self.config.api_key = key
            save_config(self.config)
            self._set_status(t("status_key_saved"))
            return True
        return False

    def translate_now(self) -> None:
        if self._busy:
            return  # one translation at a time
        if not self.config.effective_api_key():
            self._show_error(t("err_no_key"))
            self.open_settings()
            return
        if not self.config.has_hotkey():
            self._show_error(t("err_no_hotkey"))
            self.open_settings()
            return
        # One step: copy the current selection first, then translate
        # it. Falls back to the clipboard content when nothing is
        # selected (get_text_to_translate handles that).
        text = get_text_to_translate(self.clipboard, auto_copy=True)
        if not text.strip():
            self._show_error(t("err_empty"))
            return
        self._busy = True
        self._set_status(t("status_translating"))
        threading.Thread(target=self._translate_worker, args=(text,), daemon=True).start()

    def _translate_worker(self, text: str) -> None:
        try:
            result = translate(
                text,
                self.config.effective_api_key(),
                model=self.config.model,
                base_url=self.config.base_url,
                target_language=self.config.effective_target_language(),
                style=self.config.effective_translation_style(),
            )
        except TranslatorError as exc:
            self._events.put(("failed", str(exc)))
        except Exception as exc:  # keep unexpected errors user-visible, not a crash
            self._events.put(("failed", f"Translation failed: {exc}"))
        else:
            self._events.put(("finished", (text, result)))

    def _drain_events(self) -> None:
        try:
            while True:
                kind, payload = self._events.get_nowait()
                if kind == "hotkey":
                    self.translate_now()
                elif kind == "show":
                    self._show_window()
                elif kind == "settings":
                    self.open_settings()
                elif kind == "quit":
                    self.quit()
                    return
                elif kind == "finished":
                    self._busy = False
                    original, result = payload
                    self.clipboard.set_text(result)
                    self._set_last_translation(original, result)
                    self._history = add_history_entry(original, result)
                    self._refresh_history_list()
                    self._set_status(t("status_done"))
                    # Non-blocking toast: the user can paste at once.
                    self._show_toast(TranslationPopup(original, result, self.root))
                elif kind == "failed":
                    self._busy = False
                    self._show_error(payload)
        except queue.Empty:
            pass
        # Pump the tray backend (AppIndicator/GLib) and keep polling.
        try:
            if self._tray is not None:
                self._tray.pump()
        except Exception:
            pass
        try:
            if self.root.winfo_exists():
                self.root.after(200, self._drain_events)
        except Exception:
            pass

    def run(self) -> int:
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.mainloop()
        except tk.TclError:
            return 1
        return 0


def run_smoke_test() -> int:
    """Headless smoke test: create the app, show a sample toast, quit.

    Run under xvfb-run (or a real display). Returns 0 on success.
    No API key, no network, no real hotkey needed.
    """
    app = TranslatorApp(Config(api_key="sk-test", hotkey="ctrl+alt+t"))
    toast = TranslationPopup("你好，明天几点开会？",
                             "Hello, what time is the meeting tomorrow?", app.root)
    toast.show()
    app.root.after(1500, app.root.destroy)
    return app.run()
