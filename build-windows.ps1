# ai-translator v1.2.0 — build a Windows one-file exe with PyInstaller.
#
# RUN THIS ON A WINDOWS 10/11 MACHINE (not on Linux). It has NOT been
# tested in the Linux VM where the code was written; build and test it
# on Windows before distributing the exe.
#
# Requirements on the Windows machine: Python 3.12 from python.org
# (tick "Add python.exe to PATH" during install), then:
#   powershell -ExecutionPolicy Bypass -File .\build-windows.ps1
#
# Output: dist\ai-translator.exe  (one file, no installer needed).
# The user still needs to set a provider + API key + one hotkey on
# first run (Settings opens automatically), exactly as on Linux.
# This script is also run by .github/workflows/build.yml on
# windows-latest, which uploads the exe as an artifact.
#
# Notes:
# - --windowed hides the console window. Use --console instead while
#   debugging, so tracebacks are visible.
# - --paths src lets PyInstaller find the ai_translator package.
# - --collect-all customtkinter bundles CustomTkinter's themes/fonts,
#   which PyInstaller does not always pick up on its own.
# - CustomTkinter, pynput, pyperclip, pystray and Pillow are installed
#   from PyPI (CustomTkinter is the modern UI; pystray+Pillow provide
#   the tray icon on Windows).
# - The exe needs no separate install step; copy it anywhere and run.
#   Autostart on Windows is a registry Run key, set from Settings.
# - Code signing is not done by this script; Windows SmartScreen may
#   warn on first run of an unsigned exe.

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python --version
python -m pip install --upgrade pip
python -m pip install pyinstaller customtkinter==6.0.0 darkdetect==0.8.0 packaging pynput pyperclip pystray Pillow

# Sanity: source must compile and tests must pass (Tkinter tests need a
# display; on a headless Windows box they are skipped the same way).
python -m py_compile main.py src\ai_translator\*.py tests\*.py
python -m unittest discover -s tests -v

python -m PyInstaller --onefile --windowed --name ai-translator `
    --paths src `
    --collect-all customtkinter `
    --hidden-import customtkinter `
    --hidden-import darkdetect `
    --hidden-import pystray `
    --hidden-import PIL `
    main.py

Write-Host ""
Write-Host "Built: dist\ai-translator.exe"
Get-ChildItem dist\ai-translator.exe | Format-List Name, Length
