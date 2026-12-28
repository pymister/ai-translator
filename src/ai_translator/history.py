"""Translation history (v1.2.0) — local only, never sent anywhere.

Recent translations are stored in ``history.json`` next to the
config file (Linux: ``~/.config/ai-translator/history.json``;
Windows: ``%APPDATA%\\ai-translator\\history.json``; macOS:
``~/Library/Application Support/ai-translator/history.json``),
capped at 50 entries, newest first. The file is written with
mode 600 (owner-only) because it can contain the user's own text.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from .config import config_dir

MAX_HISTORY_ENTRIES = 50


@dataclass
class HistoryEntry:
    original: str
    translation: str
    time: str  # local time, ISO format, e.g. "2026-12-28 15:10:22"

    def display(self) -> str:
        """One line for the main-window list (truncated for display)."""
        orig = self.original.replace("\n", " ")
        trans = self.translation.replace("\n", " ")
        if len(orig) > 28:
            orig = orig[:28] + "…"
        if len(trans) > 28:
            trans = trans[:28] + "…"
        return f"{self.time[5:]}  {orig}  →  {trans}"


def default_history_path() -> Path:
    return config_dir() / "history.json"


def load_history(path: Path | None = None) -> list[HistoryEntry]:
    path = path or default_history_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    entries: list[HistoryEntry] = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and item.get("original") and item.get("translation"):
                entries.append(HistoryEntry(
                    original=str(item["original"]),
                    translation=str(item["translation"]),
                    time=str(item.get("time", "")) or "",
                ))
    return entries[:MAX_HISTORY_ENTRIES]


def save_history(entries: list[HistoryEntry], path: Path | None = None) -> Path:
    path = path or default_history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [asdict(e) for e in entries[:MAX_HISTORY_ENTRIES]]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def add_history_entry(original: str, translation: str,
                      path: Path | None = None) -> list[HistoryEntry]:
    """Prepend one entry (newest first), cap at 50, save, return the list."""
    entries = load_history(path)
    entries.insert(0, HistoryEntry(
        original=original,
        translation=translation,
        time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    ))
    entries = entries[:MAX_HISTORY_ENTRIES]
    save_history(entries, path)
    return entries


def clear_history(path: Path | None = None) -> None:
    path = path or default_history_path()
    try:
        path.unlink()
    except OSError:
        pass
