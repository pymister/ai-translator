#!/usr/bin/env python3
"""ai-translator v1.2.0 entry point (Tkinter).

* ``ai-translator`` / ``python3 main.py`` — GUI app (main window +
  non-blocking toast, one user-set hotkey, provider and target
  language in Settings, history, tray icon, no Qt).
* ``ai-translator --translate-once`` — translate the clipboard once and
  exit (GNOME shortcut fallback, no GUI needed; reads the clipboard
  as-is, it does not auto-copy a selection).
* ``ai-translator --smoke-test`` — GUI smoke test under xvfb-run or a
  real display: shows a sample toast and quits.

Single instance: the GUI path holds a localhost socket lock (see
single_instance.py). A second launch shows a short non-blocking
"already running" message and exits instead of opening a second
window. ``--translate-once`` is exempt — it is a one-shot command
that must keep working while the GUI app is running.

Platforms: Ubuntu 24.04 (primary, .deb), Windows 10/11 and
macOS 13+ (PyInstaller builds; build on the target OS — see
build-windows.* / build-macos.sh).
"""

import argparse
import sys
from pathlib import Path

# Vendored CustomTkinter (+ darkdetect, packaging) lives in vendor/
# next to this file — in the repo and in the installed .deb
# (/usr/share/ai-translator/vendor/). It is added to sys.path so the
# GUI works offline; CustomTkinter is not in the Ubuntu 24.04 archive.
sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from ai_translator.cli import run_translate_once  # noqa: E402
# TranslatorApp (Tkinter) is imported lazily in main() so --translate-once
# works without a display server.


def _show_already_running() -> None:
    """Visible, non-blocking "already running" message, then return.

    A small Tk window that closes by itself after ~3 seconds; on a
    machine without a display it falls back to a printed line.
    """
    try:
        from ai_translator.i18n import t

        import tkinter as tk

        root = tk.Tk()
        root.title(t("app_title"))
        label = tk.Label(root, text=t("already_running"), padx=24, pady=16,
                         font=("TkDefaultFont", 12))
        label.pack()
        root.after(3000, root.destroy)
        root.mainloop()
    except Exception:
        try:
            from ai_translator.i18n import t

            print(f"ai-translator: {t('already_running')}")
        except Exception:
            print("ai-translator: already running.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ai-translator")
    parser.add_argument("--translate-once", action="store_true", help="Translate clipboard once and exit")
    parser.add_argument("--smoke-test", action="store_true", help="GUI smoke test: show a sample toast and quit")
    args = parser.parse_args(argv)
    if args.translate_once:
        return run_translate_once()
    if args.smoke_test:
        from ai_translator.app import run_smoke_test

        return run_smoke_test()
    from ai_translator.app import TranslatorApp
    from ai_translator.single_instance import SingleInstanceLock

    lock = SingleInstanceLock()
    if not lock.acquire():
        _show_already_running()
        return 0
    try:
        return TranslatorApp().run()
    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
