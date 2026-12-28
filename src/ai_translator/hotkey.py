"""Global hotkey handling (pynput) — v1.1.1 configurable hotkey.

One hotkey is active at a time. It is set by the user in Settings —
v1.1.1 has NO default hotkey: an empty value means "not set", and
the app prompts for a hotkey on first run. Works on X11 / Xorg.
On Wayland, global hotkeys are restricted; use the GNOME shortcut
fallback (``--translate-once``) instead, see README.
"""

from __future__ import annotations

# pynput names: ctrl/shift/alt/space are written as <ctrl>, <shift>, ...
_MODIFIER_ALIASES = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "shift": "shift",
    "alt": "alt",
    "super": "super",
    "cmd": "super",
    "meta": "super",
    "win": "super",
}
_MODIFIER_ORDER = ("ctrl", "shift", "alt", "super")
# Canonical name -> pynput <...> name.
_MODIFIER_PYNPUT = {"ctrl": "ctrl", "shift": "shift", "alt": "alt", "super": "cmd"}
_SPECIAL_ALIASES = {
    "space": "space",
    "spacebar": "space",
    "enter": "enter",
    "return": "enter",
    "tab": "tab",
    "escape": "escape",
    "esc": "escape",
    "backspace": "backspace",
    "back_space": "backspace",
    "delete": "delete",
    "insert": "insert",
    "home": "home",
    "end": "end",
    "pageup": "page_up",
    "page_up": "page_up",
    "pagedown": "page_down",
    "page_down": "page_down",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
}
_SPECIAL_PYNPUT = {
    "space": "space",
    "enter": "enter",
    "tab": "tab",
    "escape": "esc",
    "backspace": "backspace",
    "delete": "delete",
    "insert": "insert",
    "home": "home",
    "end": "end",
    "page_up": "pageup",
    "page_down": "pagedown",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
}

# v1.1.1: there is NO default hotkey. An empty value means "not
# set" — the user must set one in Settings. This name is kept for
# backwards compatibility only.
DEFAULT_HOTKEY = ""
FIXED_HOTKEY = ""


def _is_main_key(part: str) -> bool:
    """True for a usable non-modifier key: a-z, 0-9, F1-F12, or a special."""
    if len(part) == 1 and (part.isalpha() or part.isdigit()):
        return True
    if part in _SPECIAL_ALIASES:
        return True
    if len(part) in (2, 3) and part.startswith("f") and part[1:].isdigit():
        return 1 <= int(part[1:]) <= 12
    return False


def validate_hotkey(hotkey: str) -> str:
    """Validate and canonicalise a hotkey string.

    Returns the canonical form: modifiers in ctrl/shift/alt/super order,
    then one main key, lower-case, ``+``-joined (a modifier + one key).
    Raises ValueError on anything unusable (empty, no modifier, no main
    key, duplicate parts, unknown key names, more than one main key).
    """
    if hotkey is None:
        raise ValueError("快捷键不能为空")
    parts = [p.strip().lower() for p in str(hotkey).replace(" ", "").split("+") if p.strip()]
    if not parts:
        raise ValueError("快捷键不能为空")
    modifiers: list[str] = []
    mains: list[str] = []
    for raw in parts:
        if raw in _MODIFIER_ALIASES:
            canon = _MODIFIER_ALIASES[raw]
            if canon in modifiers:
                raise ValueError(f"快捷键里重复了修饰键：{raw}")
            modifiers.append(canon)
        elif raw in _SPECIAL_ALIASES:
            canon = _SPECIAL_ALIASES[raw]
            mains.append(canon)
        elif _is_main_key(raw):
            mains.append(raw)
        else:
            raise ValueError(f"不支持的按键：{raw}")
    if not modifiers:
        raise ValueError("快捷键至少要包含一个修饰键（Ctrl / Shift / Alt / Super）")
    if not mains:
        raise ValueError("快捷键需要一个主键，例如字母、数字、空格或 F1–F12")
    if len(mains) > 1:
        raise ValueError("快捷键只能有一个主键")
    ordered = [m for m in _MODIFIER_ORDER if m in modifiers]
    return "+".join(ordered + mains)


def is_valid_hotkey(hotkey: str) -> bool:
    """True if *hotkey* parses as a usable combination, else False."""
    try:
        validate_hotkey(hotkey)
    except (ValueError, TypeError):
        return False
    return True


def normalize_hotkey(hotkey: str) -> str:
    """Return the canonical, lower-case form of a hotkey.

    Raises ValueError on an invalid combination (see validate_hotkey).
    """
    return validate_hotkey(hotkey)


def to_pynput_hotkey(hotkey: str) -> str:
    """Convert a canonical hotkey to pynput GlobalHotKeys form."""
    parts = []
    for part in validate_hotkey(hotkey).split("+"):
        if part in _MODIFIER_PYNPUT:
            parts.append(f"<{_MODIFIER_PYNPUT[part]}>")
        elif part in _SPECIAL_PYNPUT:
            parts.append(f"<{_SPECIAL_PYNPUT[part]}>")
        else:
            parts.append(part)
    return "+".join(parts)


def parse_hotkey(hotkey: str) -> tuple[str, ...]:
    return tuple(validate_hotkey(hotkey).split("+"))


def display_hotkey(hotkey: str) -> str:
    """Return a human-readable form of a hotkey for the UI."""
    labels = {
        "ctrl": "Ctrl",
        "shift": "Shift",
        "alt": "Alt",
        "super": "Super",
        "space": "空格",
        "enter": "回车",
        "tab": "Tab",
        "escape": "Esc",
        "backspace": "退格",
        "delete": "Delete",
        "insert": "Insert",
        "home": "Home",
        "end": "End",
        "page_up": "PgUp",
        "page_down": "PgDn",
        "up": "↑",
        "down": "↓",
        "left": "←",
        "right": "→",
    }
    try:
        parts = validate_hotkey(hotkey).split("+")
    except ValueError:
        return "未设置"
    out = []
    for part in parts:
        if part in labels:
            out.append(labels[part])
        elif part.startswith("f") and part[1:].isdigit():
            out.append(part.upper())
        else:
            out.append(part.upper())
    return " + ".join(out)


class HotkeyListener:
    """Wraps pynput's GlobalHotKeys; start/stop are safe to call twice.

    v0.3.1: uses the hotkey it is given (validated); use restart() to
    switch to a new combination without restarting the app.
    """

    def __init__(self, hotkey: str, callback) -> None:
        self.hotkey = validate_hotkey(hotkey)
        self.callback = callback
        self._listener = None

    @property
    def is_running(self) -> bool:
        return self._listener is not None

    def start(self) -> None:
        from pynput import keyboard

        if self._listener is not None:
            self.stop()
        mapping = {to_pynput_hotkey(self.hotkey): self.callback}
        self._listener = keyboard.GlobalHotKeys(mapping)
        self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None

    def restart(self, new_hotkey: str) -> str:
        """Switch to *new_hotkey* (validated) and restart the listener.

        Returns the canonical new hotkey. The new listener is started
        *before* the old one is stopped, so if the new listener fails
        to start the previous working hotkey keeps running. Raises
        ValueError for an invalid combination, or propagates the
        pynput error if the new listener fails to start.
        """
        canonical = validate_hotkey(new_hotkey)
        if canonical == self.hotkey and self._listener is not None:
            return canonical
        from pynput import keyboard

        new_listener = keyboard.GlobalHotKeys(
            {to_pynput_hotkey(canonical): self.callback})
        new_listener.start()
        old = self._listener
        self._listener = new_listener
        self.hotkey = canonical
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        return canonical

