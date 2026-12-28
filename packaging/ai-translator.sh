#!/bin/sh
# ai-translator launcher (installed as /usr/bin/ai-translator).
# Runs the Tkinter app with the system Python — no venv, no bundled Qt.
exec /usr/bin/python3 /usr/share/ai-translator/main.py "$@"
