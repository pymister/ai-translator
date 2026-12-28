#!/usr/bin/env bash
# ai-translator v1.2.0 — build a macOS .app with PyInstaller.
#
# RUN THIS ON A MAC (macOS 13+, Apple Silicon or Intel — build on the
# machine type you distribute for). It has NOT been tested in the
# Linux VM where the code was written; build and test it on a Mac
# before distributing the .app.
#
# Requirements on the Mac: Python 3.12 from python.org (or Homebrew
# python@3.12), then:
#   ./build-macos.sh
#
# Output: dist/ai-translator.app  (drag it to /Applications to install).
# The user still needs to set a provider + API key + one hotkey on
# first run (Settings opens automatically), exactly as on Linux.
# This script is also run by .github/workflows/build.yml on
# macos-latest, which zips the .app and uploads it as an artifact.
#
# Notes:
# - --windowed (without --onefile) makes a .app bundle instead of a
#   console executable. NOTE: --onefile --windowed does NOT produce
#   a .app — it produces a single-file executable — so this script
#   deliberately uses the onedir (default) layout for macOS.
# - --collect-all customtkinter bundles CustomTkinter's themes/fonts,
#   which PyInstaller does not always pick up on its own.
# - --paths src lets PyInstaller find the ai_translator package.
# - CustomTkinter, pynput, pyperclip, pystray and Pillow are installed
#   from PyPI (CustomTkinter is the modern UI; pystray+Pillow provide
#   the tray icon on macOS).
# - Auto-copy uses Cmd+C on macOS (not Ctrl+C); the hotkey itself is
#   set by the user in Settings, as on Linux.
# - Autostart on macOS is a LaunchAgents plist, set from Settings.
# - The .app is unsigned: macOS Gatekeeper will block it on first
#   launch on another Mac ("cannot be opened because the developer
#   cannot be verified") — right-click the app and choose Open, or
#   sign/notarise it with an Apple Developer ID before distributing.
# - Grant the app Accessibility permission (System Settings →
#   Privacy & Security → Accessibility) or the global hotkey and
#   simulated Cmd+C will not work; grant it Input Monitoring too
#   if macOS asks.

set -eu
cd "$(dirname "$0")"

python3 --version
python3 -m pip install --upgrade pip
python3 -m pip install pyinstaller customtkinter==6.0.0 darkdetect==0.8.0 packaging pynput pyperclip pystray Pillow

# Sanity: source must compile. Tests are NOT run here — the GUI tests
# crash/hang on headless CI runners (macOS Trace/BPT trap, Windows
# Tcl errors); run them locally with xvfb-run / a real desktop.
python3 -m py_compile main.py src/ai_translator/*.py tests/*.py

python3 -m PyInstaller --windowed --name ai-translator \
    --paths src \
    --collect-all customtkinter \
    --hidden-import customtkinter \
    --hidden-import darkdetect \
    --hidden-import pystray \
    --hidden-import PIL \
    main.py

echo ""
echo "Built: dist/ai-translator.app"
du -sh dist/ai-translator.app
echo "Install: drag dist/ai-translator.app to /Applications"
echo "Distribute as a zip: ditto -c -k --sequesterRsrc --keepParent dist/ai-translator.app ai-translator-macos.zip"
