"""Windows for v1.2.0 (CustomTkinter) — no tray icon in the UI code
itself (see tray.py), no Qt.

CustomTkinter 6.0.0 (MIT) is vendored in ``vendor/`` — it is not
in the Ubuntu 24.04 apt archive — and ``main.py`` adds it to
``sys.path``.

* :class:`Toast` / :class:`TranslationPopup` — a small non-blocking
  toast after a successful translation, as a rounded card matching
  the theme. It does NOT steal focus, is NOT always-on-top, and
  auto-closes after ~3.5 seconds, so the user can keep typing and
  press Ctrl+V immediately without dismissing anything. The full
  result is also kept in the main window (original + translation),
  so it can be re-read there.
* :class:`ErrorPopup` — same toast style for failures: status line
  + toast, never a modal that must be dismissed.
* :class:`SettingsDialog` — tabbed dialog (Provider / Hotkey /
  Language / Appearance): provider dropdown (auto-fills base URL
  and model), API key, model, base URL, translation style, target
  language, UI language, one hotkey field (required, no default —
  the user sets a hotkey of their own), appearance mode, and the
  autostart checkbox. Returns a 10-tuple from :meth:`settings`,
  or None if cancelled.
* :class:`ApiKeyDialog` — small first-run key dialog (kept for
  backwards compatibility; the app's first-run flow uses Settings).
"""

from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from .autostart import is_autostart_enabled
from .hotkey import validate_hotkey
from .i18n import LANGUAGE_LABELS, SUPPORTED_LANGUAGES, t
from .providers import PROVIDERS, TARGET_LANGUAGES
from .translator import TRANSLATION_STYLES

# Toast auto-close: long enough to glance at, never blocks the user.
TOAST_AUTO_CLOSE_MS = 3500
# Backwards-compatible alias (v1.0 code imported POPUP_AUTO_CLOSE_MS).
POPUP_AUTO_CLOSE_MS = TOAST_AUTO_CLOSE_MS


def _bottom_right(window, width: int = 520, height: int = 240) -> None:
    """Place a toast at the bottom-right of the screen (best effort)."""
    try:
        window.update_idletasks()
        x = max(window.winfo_screenwidth() - width - 24, 0)
        y = max(window.winfo_screenheight() - height - 48, 0)
        window.geometry(f"{width}x{height}+{x}+{y}")
    except Exception:
        pass


def _center(window, width: int = 600, height: int = 620) -> None:
    """Centre a window on the screen (best effort)."""
    try:
        window.update_idletasks()
        x = (window.winfo_screenwidth() - width) // 2
        y = (window.winfo_screenheight() - height) // 3
        window.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
    except Exception:
        pass


class _ToastBase(ctk.CTkToplevel):
    """Non-blocking toast: no focus, no topmost, no grab, auto-close.

    A rounded card matching the current theme. Clicking anywhere
    on it closes it early. It never calls ``focus_force`` /
    ``grab_set`` / ``lift``, so typing and pasting in other
    windows keep working while it is visible.
    """

    def __init__(self, parent, title: str, heading: str, heading_color: str) -> None:
        super().__init__(parent)
        self.title(title)
        self.resizable(True, True)
        self._close_after_id = None
        self._closed = False

        frame = ctk.CTkFrame(self, corner_radius=14)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        head = ctk.CTkLabel(frame, text=heading, font=("TkDefaultFont", 13, "bold"),
                            text_color=heading_color, wraplength=460)
        head.pack(anchor="w", padx=12, pady=(10, 6))
        self.body = ctk.CTkFrame(frame, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self.bind("<Button-1>", lambda _e: self.close())
        self.bind("<Escape>", lambda _e: self.close())
        self.protocol("WM_DELETE_WINDOW", self.close)
        _bottom_right(self)

    def _schedule_close(self) -> None:
        self._close_after_id = self.after(TOAST_AUTO_CLOSE_MS, self.close)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._close_after_id is not None:
            try:
                self.after_cancel(self._close_after_id)
            except Exception:
                pass
        try:
            self.destroy()
        except Exception:
            pass

    def show(self) -> None:
        """Show without stealing focus. Alias: show_and_raise."""
        try:
            self.deiconify()
        except Exception:
            pass
        self._schedule_close()

    def show_and_raise(self) -> None:
        # Backwards-compatible name; v1.2.0 deliberately does NOT raise
        # or focus the toast.
        self.show()


# Backwards-compatible name: the old blocking popup is now a toast.
Toast = _ToastBase


def _text_box(parent, text: str, bold: bool = False) -> ctk.CTkTextbox:
    box = ctk.CTkTextbox(parent, wrap="word", height=64,
                         font=("TkDefaultFont", 12, "bold" if bold else "normal"))
    box.insert("1.0", text)
    box.configure(state="disabled")
    box.pack(fill="x", pady=(2, 6))
    return box


class TranslationPopup(_ToastBase):
    """Success toast: original + translation + 'copied to clipboard'."""

    def __init__(self, original: str, translation: str, parent=None) -> None:
        super().__init__(parent, t("toast_done_title"), t("toast_done_title"), "#1a7f37")
        self.original = original
        self.translation = translation
        ctk.CTkLabel(self.body, text=t("label_original")).pack(anchor="w")
        self.original_box = _text_box(self.body, original)
        ctk.CTkLabel(self.body, text=t("label_translation")).pack(anchor="w")
        self.translation_box = _text_box(self.body, translation, bold=True)
        # Backwards-compatible label attributes used by the tests.
        self.original_label = self.original_box
        self.translation_label = self.translation_box
        ctk.CTkLabel(self.body, text=t("toast_copied_note"),
                     text_color="#666666", wraplength=460).pack(anchor="w")


class ErrorPopup(_ToastBase):
    """Failure toast: never fail silently, never block the user."""

    def __init__(self, message: str, parent=None) -> None:
        super().__init__(parent, t("toast_failed_title"), t("toast_failed_title"), "#c0392b")
        self.message = message
        self.message_box = _text_box(self.body, message)
        self.message_label = self.message_box


class ApiKeyDialog(ctk.CTkToplevel):
    """First-run dialog: ask for the API key and save it."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.title(t("settings_key_title"))
        self.resizable(False, False)
        self._result: str | None = None
        frame = ctk.CTkFrame(self, corner_radius=12)
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        ctk.CTkLabel(frame, text=t("settings_key")).pack(anchor="w", padx=12, pady=(10, 0))
        self.key_edit = ctk.CTkEntry(frame, width=460, show="*")
        self.key_edit.pack(fill="x", padx=12, pady=(4, 8))
        self.key_edit.focus_set()
        ctk.CTkLabel(frame, text=t("settings_key_body"), wraplength=460).pack(
            anchor="w", padx=12, pady=(0, 12))
        buttons = ctk.CTkFrame(frame, fg_color="transparent")
        buttons.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkButton(buttons, text=t("btn_save"), command=self._save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(buttons, text=t("btn_cancel"), command=self._cancel,
                      fg_color="transparent", border_width=1).pack(side="right")
        self.bind("<Return>", lambda _e: self._save())
        self.bind("<Escape>", lambda _e: self._cancel())
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        if parent is not None:
            try:
                self.transient(parent)
                self.grab_set()
            except Exception:
                pass
        _center(self, 520, 280)

    def _save(self) -> None:
        self._result = self.key_edit.get().strip()
        self.destroy()

    def _cancel(self) -> None:
        self._result = None
        self.destroy()

    def api_key(self) -> str:
        """Return the typed key after the dialog closes ('' if cancelled)."""
        self.wait_window(self)
        return self._result or ""


class SettingsDialog(ctk.CTkToplevel):
    """Settings dialog (v1.2.0) — tabbed: Provider / Hotkey /
    Language / Appearance.

    Provider tab: provider dropdown, API key, model, base URL,
    translation style. Hotkey tab: the one hotkey field (required,
    no default) with a record button. Language tab: target
    language, UI language. Appearance tab: appearance mode
    (follow system / light / dark) and the start-on-login checkbox.
    Choosing a provider auto-fills its base URL and default model
    (Custom leaves both editable).

    Returns ``(api_key_or_None, provider, base_url, model,
    target_language, ui_language, hotkey, style, autostart,
    appearance_mode)`` from :meth:`settings`, or ``None`` if
    cancelled. ``api_key`` is None when the key field was left
    blank, meaning "keep the existing key".
    """

    _PURE_MODIFIERS = {
        "Control_L", "Control_R", "Shift_L", "Shift_R",
        "Alt_L", "Alt_R", "Super_L", "Super_R", "Meta_L", "Meta_R",
    }

    def __init__(self, parent=None, config=None) -> None:
        super().__init__(parent)
        self.title(t("settings_title"))
        self.resizable(False, False)
        self._result = None
        self._capturing = False
        self._config = config

        self.tabs = ctk.CTkTabview(self, corner_radius=12)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        self.tabs.add(t("tab_provider"))
        self.tabs.add(t("tab_hotkey"))
        self.tabs.add(t("tab_language"))
        self.tabs.add(t("tab_appearance"))

        self._build_provider_tab(config)
        self._build_hotkey_tab(config)
        self._build_language_tab(config)
        self._build_appearance_tab(config)

        self.error_label = ctk.CTkLabel(self, text="", text_color="#c0392b",
                                        wraplength=520)
        self.error_label.pack(anchor="w", padx=22, pady=(0, 4))
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkButton(buttons, text=t("btn_save"), command=self._save).pack(side="right", padx=(8, 0))
        ctk.CTkButton(buttons, text=t("btn_cancel"), command=self._cancel,
                      fg_color="transparent", border_width=1).pack(side="right")
        self.bind("<Return>", lambda _e: self._save())
        self.bind("<Escape>", lambda _e: self._cancel())
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        if parent is not None:
            try:
                self.transient(parent)
                self.grab_set()
            except Exception:
                pass
        _center(self, 600, 640)
        self.key_edit.focus_set()

    # -- tabs ------------------------------------------------------------
    def _build_provider_tab(self, config) -> None:
        frame = self.tabs.tab(t("tab_provider"))
        ctk.CTkLabel(frame, text=t("settings_provider")).pack(anchor="w", padx=12, pady=(10, 0))
        self.provider_var = tk.StringVar()
        provider_labels = [info["label"] for _pid, info in PROVIDERS.items()]
        self.provider_combo = ctk.CTkComboBox(frame, variable=self.provider_var,
                                              values=provider_labels, state="readonly", width=460)
        self._provider_labels_by_id = {info["label"]: pid for pid, info in PROVIDERS.items()}
        current_provider = "deepseek"
        if config is not None:
            current_provider = config.effective_provider()
        self.provider_combo.set(PROVIDERS[current_provider]["label"])
        self.provider_combo.pack(fill="x", padx=12, pady=(4, 2))
        self.provider_combo.configure(command=lambda _v: self._on_provider_change())
        ctk.CTkLabel(frame, text=t("settings_provider_hint"), text_color="#666666",
                     wraplength=460).pack(anchor="w", padx=12, pady=(0, 8))

        ctk.CTkLabel(frame, text=t("settings_key")).pack(anchor="w", padx=12)
        self.key_edit = ctk.CTkEntry(frame, width=460, show="*")
        if config is not None and config.api_key:
            self.key_edit.insert(0, config.api_key)
        self.key_edit.pack(fill="x", padx=12, pady=(4, 2))
        ctk.CTkLabel(frame, text=t("settings_key_hint"), text_color="#666666",
                     wraplength=460).pack(anchor="w", padx=12, pady=(0, 8))

        ctk.CTkLabel(frame, text=t("settings_model")).pack(anchor="w", padx=12)
        self.model_edit = ctk.CTkEntry(frame, width=460)
        if config is not None:
            self.model_edit.insert(0, config.model)
        self.model_edit.pack(fill="x", padx=12, pady=(4, 4))
        ctk.CTkLabel(frame, text=t("settings_base_url")).pack(anchor="w", padx=12)
        self.base_url_edit = ctk.CTkEntry(frame, width=460)
        if config is not None:
            self.base_url_edit.insert(0, config.base_url)
        self.base_url_edit.pack(fill="x", padx=12, pady=(4, 8))

        ctk.CTkLabel(frame, text=t("settings_style")).pack(anchor="w", padx=12)
        self.style_var = tk.StringVar()
        style_labels = [label for _value, label in TRANSLATION_STYLES]
        self._style_by_label = {label: value for value, label in TRANSLATION_STYLES}
        self.style_combo = ctk.CTkComboBox(frame, variable=self.style_var,
                                           values=style_labels, state="readonly", width=460)
        style_value = "concise"
        if config is not None:
            style_value = config.effective_translation_style()
        for value, label in TRANSLATION_STYLES:
            if value == style_value:
                self.style_combo.set(label)
        self.style_combo.pack(fill="x", padx=12, pady=(4, 2))
        ctk.CTkLabel(frame, text=t("settings_style_hint"), text_color="#666666",
                     wraplength=460).pack(anchor="w", padx=12, pady=(0, 8))

    def _build_hotkey_tab(self, config) -> None:
        frame = self.tabs.tab(t("tab_hotkey"))
        ctk.CTkLabel(frame, text=t("settings_hotkey")).pack(anchor="w", padx=12, pady=(10, 0))
        hotkey_frame = ctk.CTkFrame(frame, fg_color="transparent")
        hotkey_frame.pack(fill="x", padx=12, pady=(4, 4))
        self.hotkey_edit = ctk.CTkEntry(hotkey_frame, width=300)
        if config is not None and config.effective_hotkey():
            self.hotkey_edit.insert(0, config.effective_hotkey())
        self.hotkey_edit.pack(side="left", fill="x", expand=True)
        self.capture_button = ctk.CTkButton(
            hotkey_frame, text=t("btn_capture"),
            command=lambda: self._start_capture(self.hotkey_edit))
        self.capture_button.pack(side="left", padx=(8, 0))
        self._capture_target = None
        self._capture_button = None
        ctk.CTkLabel(frame, text=t("settings_hotkey_hint"), text_color="#666666",
                     wraplength=460).pack(anchor="w", padx=12, pady=(0, 8))

    def _build_language_tab(self, config) -> None:
        frame = self.tabs.tab(t("tab_language"))
        ctk.CTkLabel(frame, text=t("settings_target")).pack(anchor="w", padx=12, pady=(10, 0))
        self.target_var = tk.StringVar()
        target_labels = [label for _value, label in TARGET_LANGUAGES]
        self._target_by_label = {label: value for value, label in TARGET_LANGUAGES}
        self.target_combo = ctk.CTkComboBox(frame, variable=self.target_var,
                                            values=target_labels, state="readonly", width=460)
        target_value = "English"
        if config is not None:
            target_value = config.effective_target_language()
        for value, label in TARGET_LANGUAGES:
            if value == target_value:
                self.target_combo.set(label)
        self.target_combo.pack(fill="x", padx=12, pady=(4, 8))

        ctk.CTkLabel(frame, text=t("settings_language")).pack(anchor="w", padx=12)
        self.language_var = tk.StringVar()
        lang_values = list(SUPPORTED_LANGUAGES)
        self.language_combo = ctk.CTkComboBox(frame, variable=self.language_var,
                                              values=[LANGUAGE_LABELS[v] for v in lang_values],
                                              state="readonly", width=460)
        lang_setting = "auto"
        if config is not None:
            lang_setting = config.ui_language if config.ui_language in SUPPORTED_LANGUAGES else "auto"
        self.language_combo.set(LANGUAGE_LABELS[lang_setting])
        self.language_combo.pack(fill="x", padx=12, pady=(4, 2))
        ctk.CTkLabel(frame, text=t("settings_language_hint"), text_color="#666666",
                     wraplength=460).pack(anchor="w", padx=12, pady=(0, 8))

    def _build_appearance_tab(self, config) -> None:
        frame = self.tabs.tab(t("tab_appearance"))
        ctk.CTkLabel(frame, text=t("settings_appearance")).pack(anchor="w", padx=12, pady=(10, 0))
        self._appearance_labels = {
            "system": t("appearance_system"),
            "light": t("appearance_light"),
            "dark": t("appearance_dark"),
        }
        self._appearance_by_label = {label: value for value, label in self._appearance_labels.items()}
        self.appearance_segmented = ctk.CTkSegmentedButton(
            frame, values=list(self._appearance_labels.values()))
        appearance_value = "system"
        if config is not None:
            appearance_value = config.effective_appearance_mode()
        self.appearance_segmented.set(self._appearance_labels[appearance_value])
        self.appearance_segmented.pack(fill="x", padx=12, pady=(4, 2))
        ctk.CTkLabel(frame, text=t("settings_appearance_hint"), text_color="#666666",
                     wraplength=460).pack(anchor="w", padx=12, pady=(0, 8))

        self.autostart_var = tk.BooleanVar()
        autostart_on = False
        if config is not None:
            autostart_on = bool(config.autostart) or is_autostart_enabled()
        self.autostart_var.set(autostart_on)
        ctk.CTkCheckBox(frame, text=t("settings_autostart"),
                        variable=self.autostart_var).pack(anchor="w", padx=12, pady=(0, 2))
        ctk.CTkLabel(frame, text=t("settings_autostart_hint"), text_color="#666666",
                     wraplength=460).pack(anchor="w", padx=12, pady=(0, 8))

    # -- provider ------------------------------------------------------
    def _selected_provider(self) -> str:
        label = self.provider_var.get()
        return self._provider_labels_by_id.get(label, "deepseek")

    def _on_provider_change(self) -> None:
        provider_id = self._selected_provider()
        if provider_id == "custom":
            return  # leave base URL / model editable as-is
        from .providers import provider_defaults

        defaults = provider_defaults(provider_id)
        self.base_url_edit.delete(0, "end")
        self.base_url_edit.insert(0, defaults["base_url"])
        self.model_edit.delete(0, "end")
        self.model_edit.insert(0, defaults["model"])

    # -- capture: press the keys to record them -----------------------
    def _start_capture(self, target=None) -> None:
        self._capturing = True
        self._capture_target = target if target is not None else self.hotkey_edit
        self._capture_button = self.capture_button
        self.error_label.configure(text="")
        self._capture_button.configure(text=t("btn_capturing"))
        self.focus_set()
        self.bind("<KeyPress>", self._on_capture_key)

    def _stop_capture(self) -> None:
        self._capturing = False
        try:
            self.unbind("<KeyPress>")
        except Exception:
            pass
        self.capture_button.configure(text=t("btn_capture"))

    def _on_capture_key(self, event) -> None:
        if not self._capturing:
            return
        keysym = event.keysym or ""
        if keysym == "Escape":
            self._stop_capture()
            return
        if keysym in self._PURE_MODIFIERS:
            return
        parts: list[str] = []
        state = event.state or 0
        if state & 0x4:
            parts.append("ctrl")
        if state & 0x1:
            parts.append("shift")
        if state & 0x8:
            parts.append("alt")
        if state & 0x40:
            parts.append("super")
        key = keysym.lower()
        if key in ("space",):
            parts.append("space")
        elif key.startswith("f") and key[1:].isdigit():
            parts.append(key)
        elif len(key) == 1:
            parts.append(key)
        elif key in ("return", "tab", "escape", "backspace", "delete",
                     "insert", "home", "end", "page_up", "page_down",
                     "up", "down", "left", "right"):
            parts.append(key)
        else:
            self.error_label.configure(text=t("err_unrecognised_key", key=keysym))
            return
        try:
            canonical = validate_hotkey("+".join(parts))
        except ValueError as exc:
            self.error_label.configure(text=str(exc))
            return
        target = self._capture_target if self._capture_target is not None else self.hotkey_edit
        target.delete(0, "end")
        target.insert(0, canonical)
        self._stop_capture()
        target.focus_set()

    # -- save / cancel -------------------------------------------------
    def _save(self) -> None:
        if self._capturing:
            self._stop_capture()
        provider_id = self._selected_provider()
        base_url = self.base_url_edit.get().strip()
        model = self.model_edit.get().strip()
        if not base_url:
            self.error_label.configure(text=t("err_no_provider"))
            return
        if not model:
            self.error_label.configure(text=t("settings_model") + " — required")
            return
        target_language = self._target_by_label.get(self.target_var.get(), "English")
        lang_label = self.language_var.get()
        ui_language = "auto"
        for value, label in LANGUAGE_LABELS.items():
            if label == lang_label:
                ui_language = value
        primary_raw = self.hotkey_edit.get().strip()
        if not primary_raw:
            self.error_label.configure(text=t("err_no_hotkey"))
            return
        try:
            canonical = validate_hotkey(primary_raw)
        except ValueError as exc:
            self.error_label.configure(text=str(exc))
            return
        style = self._style_by_label.get(self.style_var.get(), "concise")
        autostart = bool(self.autostart_var.get())
        appearance_mode = self._appearance_by_label.get(
            self.appearance_segmented.get(), "system")
        key = self.key_edit.get().strip()
        self._result = (key if key else None, provider_id, base_url, model,
                        target_language, ui_language, canonical, style,
                        autostart, appearance_mode)
        self.destroy()

    def _cancel(self) -> None:
        if self._capturing:
            self._stop_capture()
        self._result = None
        self.destroy()

    def settings(self):
        """Return the 10-tuple above, or None when cancelled."""
        self.wait_window(self)
        return self._result
