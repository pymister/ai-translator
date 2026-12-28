# Known bugs

## 2026-12-28 — Tray icon remains after closing the main window on Ubuntu
- Reported by: wang, 2026-12-28
- Version: v1.2.0 (Ubuntu 24.04)
- Symptom: clicking the X to close the main window exits the window, but the tray icon in the top-right corner is still there.
- Expected: closing the main window should either quit the app completely (and remove the tray icon) or minimise to tray with a clear way to quit from the tray menu; in either case the tray icon must not be left orphaned after the app has exited.
- Status: open, deferred by user decision 2026-12-28 — fix in the next version, not v1.2.0.
