"""Start on login (v1.2.0) — per-OS autostart, no extra tools.

* Linux: a ``ai-translator.desktop`` file in
  ``~/.config/autostart/`` (``Exec=ai-translator``).
* Windows: a ``Run`` key under
  ``HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run``
  (value name ``ai-translator``), pointing at the installed exe
  (or ``python main.py`` when run from source). Registry is the
  simpler reliable option on Windows: creating a Startup-folder
  shortcut (``.lnk``) needs pywin32, which is not installed by
  default.
* macOS: a ``com.ai-translator.plist`` in
  ``~/Library/LaunchAgents/`` with ``RunAtLoad`` set.

All three are best-effort: :func:`set_autostart` returns False
(and never raises) when the OS entry cannot be written, and the
app keeps working without autostart.
"""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path

APP_ID = "ai-translator"
DESKTOP_FILENAME = "ai-translator.desktop"
PLIST_FILENAME = "com.ai-translator.plist"


def _linux_autostart_path() -> Path:
    return Path.home() / ".config" / "autostart" / DESKTOP_FILENAME


def _macos_autostart_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / PLIST_FILENAME


def _executable_command() -> str:
    """Command that launches this app on this OS (for autostart entries)."""
    if getattr(sys, "frozen", False):
        # PyInstaller one-file exe / .app: sys.executable is the app.
        return sys.executable
    main_py = Path(__file__).resolve().parents[2] / "main.py"
    if platform.system() == "Windows":
        return f'"{sys.executable}" "{main_py}"'
    return f"{sys.executable} {main_py}"


def _linux_desktop_content() -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=ai-translator 翻译助手\n"
        "Comment=ai-translator translation helper\n"
        "Exec=ai-translator\n"
        "Icon=ai-translator\n"
        "Terminal=false\n"
        "Categories=Utility;Office;\n"
        "X-GNOME-Autostart-enabled=true\n"
    )


def _macos_plist_content() -> str:
    command = _executable_command()
    # ProgramArguments needs separate argv items; split a quoted
    # "python main.py" command into two arguments.
    if '"' in command:
        parts = [p for p in command.replace('"', "").split(" ") if p]
    else:
        parts = command.split(" ")
    args = "".join(f"\n\t\t<string>{a}</string>" for a in parts)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        "<plist version=\"1.0\">\n<dict>\n"
        "\t<key>Label</key>\n\t<string>com.ai-translator</string>\n"
        f"\t<key>ProgramArguments</key>\n\t<array>{args}\n\t</array>\n"
        "\t<key>RunAtLoad</key>\n\t<true/>\n"
        "</dict>\n</plist>\n"
    )


def _windows_run_key():
    """Return (winreg, key-path) or (None, None) when not on Windows."""
    if platform.system() != "Windows":
        return None, None
    try:
        import winreg
    except ImportError:
        return None, None
    return winreg, r"Software\Microsoft\Windows\CurrentVersion\Run"


def is_autostart_enabled() -> bool:
    """True when this OS's autostart entry currently exists."""
    system = platform.system()
    try:
        if system == "Windows":
            winreg, key_path = _windows_run_key()
            if winreg is None:
                return False
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                    winreg.QueryValueEx(key, APP_ID)
                return True
            except OSError:
                return False
        if system == "Darwin":
            return _macos_autostart_path().exists()
        return _linux_autostart_path().exists()
    except Exception:
        return False


def set_autostart(enabled: bool) -> bool:
    """Create (True) or remove (False) the autostart entry. Never raises."""
    system = platform.system()
    try:
        if system == "Windows":
            winreg, key_path = _windows_run_key()
            if winreg is None:
                return False
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
                                winreg.KEY_SET_VALUE) as key:
                if enabled:
                    winreg.SetValueEx(key, APP_ID, 0, winreg.REG_SZ,
                                      _executable_command())
                else:
                    try:
                        winreg.DeleteValue(key, APP_ID)
                    except OSError:
                        pass
            return True
        if system == "Darwin":
            path = _macos_autostart_path()
            if enabled:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(_macos_plist_content(), encoding="utf-8")
            else:
                try:
                    path.unlink()
                except OSError:
                    pass
            return True
        path = _linux_autostart_path()
        if enabled:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(_linux_desktop_content(), encoding="utf-8")
            try:
                os.chmod(path, 0o644)
            except OSError:
                pass
        else:
            try:
                path.unlink()
            except OSError:
                pass
        return True
    except Exception:
        return False


def autostart_location() -> str:
    """Human-readable location of this OS's autostart entry (for docs/UI)."""
    system = platform.system()
    if system == "Windows":
        return r"Registry: HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
    if system == "Darwin":
        return "~/Library/LaunchAgents/com.ai-translator.plist"
    return "~/.config/autostart/ai-translator.desktop"
