"""Clipboard handling (v1.2.0, Tkinter) — Windows, macOS, Linux.

The GUI app uses Tk's clipboard when a Tk root exists (most reliable
on Ubuntu X11), falling back to pyperclip, then to wl-paste/wl-copy
(Wayland) or xclip / xsel (X11) subprocesses. The CLI
(``--translate-once``) has no Tk root, so it uses pyperclip /
subprocess. Tests use :class:`InMemoryClipboard`, which needs no
display server or real clipboard.
"""

from __future__ import annotations

import shutil
import subprocess
import time


class ClipboardUnavailableError(Exception):
    """No clipboard backend is available (see README troubleshooting)."""


class InMemoryClipboard:
    """Test / fallback clipboard that just holds text in memory."""

    def __init__(self, text: str = "") -> None:
        self._text = text

    def get_text(self) -> str:
        return self._text

    def set_text(self, text: str) -> None:
        self._text = text


class PyperclipClipboard:
    """Clipboard via pyperclip (works on X11; on Wayland see README)."""

    def get_text(self) -> str:
        import pyperclip

        return pyperclip.paste() or ""

    def set_text(self, text: str) -> None:
        import pyperclip

        pyperclip.copy(text)


class TkClipboard:
    """Clipboard via a Tk root window (``clipboard_get`` / ``clipboard_append``).

    Works on X11 as long as the Tk app is running. ``clipboard_get``
    raises ``tkinter.TclError`` when the clipboard is empty, which we
    treat as empty text rather than an error.
    """

    def __init__(self, root) -> None:
        self._root = root

    def get_text(self) -> str:
        try:
            return self._root.clipboard_get() or ""
        except Exception:
            return ""

    def set_text(self, text: str) -> None:
        self._root.clipboard_clear()
        self._root.clipboard_append(text)
        # Push the new content out to the X selection owner immediately.
        try:
            self._root.update()
        except Exception:
            pass


class SubprocessClipboard:
    """Clipboard via a system tool, per OS.

    macOS: pbpaste / pbcopy. Linux: wl-paste/wl-copy (Wayland),
    xclip or xsel (X11). Windows: no subprocess backend — Tk or
    pyperclip is used instead. Used when neither Tk nor pyperclip
    is available.
    """

    def __init__(self) -> None:
        import platform

        system = platform.system()
        if system == "Darwin" and shutil.which("pbpaste") and shutil.which("pbcopy"):
            self._get_cmd = ["pbpaste"]
            self._set_cmd = ["pbcopy"]
        elif shutil.which("wl-paste") and shutil.which("wl-copy"):
            self._get_cmd = ["wl-paste", "--no-newline"]
            self._set_cmd = ["wl-copy"]
        elif shutil.which("xclip"):
            self._get_cmd = ["xclip", "-selection", "clipboard", "-o"]
            self._set_cmd = ["xclip", "-selection", "clipboard", "-i"]
        elif shutil.which("xsel"):
            self._get_cmd = ["xsel", "--clipboard", "--output"]
            self._set_cmd = ["xsel", "--clipboard", "--input"]
        else:
            raise ClipboardUnavailableError(
                "No clipboard tool found. On Linux install xclip "
                "(sudo apt install xclip) or pyperclip; on macOS "
                "pbcopy/pbpaste are part of the system."
            )

    def get_text(self) -> str:
        out = subprocess.run(self._get_cmd, capture_output=True, timeout=5)
        return out.stdout.decode("utf-8", errors="replace")

    def set_text(self, text: str) -> None:
        subprocess.run(self._set_cmd, input=text.encode("utf-8"), timeout=5, check=True)


def copy_selection(delay: float = 0.2) -> bool:
    """Simulate Copy to copy the currently selected text.

    Ctrl+C on Windows/Linux, Cmd+C on macOS. Returns True if the
    key press was sent, False when pynput is unavailable (e.g. no
    X connection). The caller must wait ~``delay`` seconds and
    then read the clipboard; this function already sleeps that
    long before returning.
    """
    try:
        import platform

        from pynput import keyboard
        from pynput.keyboard import Controller, Key

        modifier = Key.cmd if platform.system() == "Darwin" else Key.ctrl
        controller = Controller()
        controller.press(modifier)
        controller.press("c")
        controller.release("c")
        controller.release(modifier)
        # pynput import is enough to silence linters about `keyboard`.
        _ = keyboard
    except Exception:
        return False
    time.sleep(max(delay, 0.0))
    return True


def get_text_to_translate(clipboard, auto_copy: bool = True) -> str:
    """One-step input: copy the current selection, then read it.

    With ``auto_copy`` (the hotkey / button path), first remember
    what is already in the clipboard, simulate Ctrl+C, and read the
    clipboard again. If the auto-copy yields nothing, fall back to
    the remembered clipboard text. Returns "" when both are empty.
    With ``auto_copy=False`` (the ``--translate-once`` CLI path) it
    just reads the clipboard as before.
    """
    if not auto_copy:
        try:
            return clipboard.get_text() or ""
        except Exception:
            return ""
    try:
        before = clipboard.get_text() or ""
    except Exception:
        before = ""
    copy_selection()
    try:
        text = clipboard.get_text() or ""
    except Exception:
        text = ""
    if text.strip():
        return text
    return before


def get_default_clipboard(root=None):
    """Prefer a Tk clipboard when a Tk root is given, else pyperclip,
    else a system clipboard tool (wl-copy / xclip / xsel)."""
    if root is not None:
        return TkClipboard(root)
    try:
        import pyperclip  # noqa: F401  (checked for availability only)
    except ImportError:
        return SubprocessClipboard()
    return PyperclipClipboard()
