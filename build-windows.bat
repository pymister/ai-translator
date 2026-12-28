@echo off
REM ai-translator v1.2.0 — build a Windows one-file exe with PyInstaller.
REM RUN THIS ON A WINDOWS 10/11 MACHINE (not on Linux). It has NOT been
REM tested in the Linux VM where the code was written; build and test it
REM on Windows before distributing the exe.
REM
REM Requirements: Python 3.12 from python.org (tick "Add python.exe to
REM PATH"), then double-click this file or run it from cmd.exe.
REM Output: dist\ai-translator.exe  (one file, no installer needed).
REM See build-windows.ps1 for the full notes.

python --version
if errorlevel 1 (
    echo Python is not on PATH. Install Python 3.12 from python.org and tick "Add python.exe to PATH".
    pause
    exit /b 1
)
python -m pip install --upgrade pip
python -m pip install pyinstaller customtkinter==6.0.0 darkdetect==0.8.0 packaging pynput pyperclip pystray Pillow

python -m py_compile main.py src\ai_translator\*.py tests\*.py
python -m unittest discover -s tests -v

python -m PyInstaller --onefile --windowed --name ai-translator --paths src --collect-all customtkinter --hidden-import customtkinter --hidden-import darkdetect --hidden-import pystray --hidden-import PIL main.py

echo.
echo Built: dist\ai-translator.exe
dir dist\ai-translator.exe
pause
