"""Single-instance enforcement (v1.2.0) — portable across
Windows, macOS and Linux.

The app must not run twice: a second launch exits cleanly with a
short "already running" message instead of opening a second main
window and a second hotkey listener.

Mechanism: a TCP socket bound to 127.0.0.1 on a fixed high port
(47831). Binding succeeds only for the first instance; a second
launch gets "address already in use" and knows another instance
is running. The operating system releases the socket automatically
when the holder process dies, so a crashed instance can never
leave a stale lock behind — there is no lock file to go stale.
The lock file under ``~/.config/ai-translator/`` (Windows:
``%APPDATA%\\ai-translator\\``; macOS: ``~/Library/Application
Support/ai-translator/``) only records the holder's PID for
diagnostics; it is never used to decide whether the app is
running.

On Linux the same socket approach is used (it is simpler and
more portable than ``fcntl.flock``, which does not exist on
Windows).
"""

from __future__ import annotations

import os
import socket
from pathlib import Path

# Fixed localhost port for the single-instance socket. High and
# unassigned; if another program ever used it, a second launch
# would wrongly report "already running" — that has not happened
# in practice, and the port is documented here so it can change.
LOCK_PORT = 47831
LOCK_HOST = "127.0.0.1"


def _config_dir() -> Path:
    """Per-OS config directory for the lock/PID file."""
    import platform

    system = platform.system()
    if system == "Windows":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "ai-translator"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "ai-translator"
    return Path.home() / ".config" / "ai-translator"


def default_lock_path() -> Path:
    return _config_dir() / "instance.lock"


def _pid_alive(pid: int) -> bool:
    """True if *pid* is a live process."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


class SingleInstanceLock:
    """Exclusive lock for one running instance of the app.

    Usage::

        lock = SingleInstanceLock()
        if not lock.acquire():
            # another instance is running — show a message and exit
        ...
        lock.release()  # optional; the OS releases it on exit anyway
    """

    def __init__(self, lock_path: Path | None = None, port: int = LOCK_PORT) -> None:
        self.lock_path = Path(lock_path) if lock_path is not None else default_lock_path()
        self.port = port
        self._socket: socket.socket | None = None
        self._acquired = False

    @property
    def is_acquired(self) -> bool:
        return self._acquired

    @property
    def holder_pid(self) -> int | None:
        """PID recorded in the lock file, if any (diagnostics only)."""
        try:
            text = self.lock_path.read_text(encoding="utf-8").strip()
            return int(text) if text else None
        except (OSError, ValueError):
            return None

    def acquire(self) -> bool:
        """Try to take the lock. False when another instance holds it."""
        if self._acquired:
            return True
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            # SO_REUSEADDR must NOT be set here: a second bind to the
            # same port must fail, which is how we detect the other
            # instance.
            sock.bind((LOCK_HOST, self.port))
            sock.listen(1)
        except OSError:
            try:
                sock.close()
            except Exception:
                pass
            return False
        self._socket = sock
        self._acquired = True
        # Record our PID for diagnostics (best effort; never blocks).
        try:
            self.lock_path.parent.mkdir(parents=True, exist_ok=True)
            self.lock_path.write_text(str(os.getpid()), encoding="utf-8")
        except OSError:
            pass
        return True

    def release(self) -> None:
        if not self._acquired:
            return
        self._acquired = False
        if self._socket is not None:
            try:
                self._socket.close()
            except Exception:
                pass
            self._socket = None

    def __enter__(self) -> "SingleInstanceLock":
        self.acquire()
        return self

    def __exit__(self, *exc) -> None:
        self.release()


def is_already_running(lock_path: Path | None = None, port: int = LOCK_PORT) -> bool:
    """True when another instance currently holds the lock."""
    lock = SingleInstanceLock(lock_path, port=port)
    if lock.acquire():
        lock.release()
        return False
    return True
