"""System-tray icon (v1.2.0).

Backends, tried in order:

* Linux — Ayatana AppIndicator3 via PyGObject (``python3-gi`` +
  ``gir1.2-ayatanaappindicator3-0.1``, installed by the .deb).
  Falls back to classic AppIndicator3 when Ayatana is absent.
  The icon is the installed theme icon ``ai-translator`` and shows
  in the top bar on Ubuntu (GNOME ships the AppIndicator
  extension by default). The GLib main context is pumped from
  the Tk event loop (see :meth:`TrayIcon.pump`), so no separate
  Gtk main loop is needed.
* Windows / macOS — ``pystray`` (with Pillow for the icon image).
  pystray is not part of the standard library: on Windows/macOS
  it is installed by the PyInstaller build scripts
  (``build-windows.*`` / ``build-macos.sh``). When it is missing,
  there is no tray icon.
* Anything else — no tray icon. The app still works normally;
  closing the main window then quits the app (see app.py).

Menu (where the backend supports it): Show main window,
Settings, Quit. The tray icon never fakes a menu: if no backend
is available, :meth:`TrayIcon.start` returns False and the app
behaves as a plain windowed app.
"""

from __future__ import annotations

import platform


class TrayIcon:
    """Tray icon with a Show / Settings / Quit menu.

    *on_show*, *on_settings* and *on_quit* are callables invoked
    from the tray menu (they run on the Tk thread for the
    AppIndicator backend; pystray invokes them on its own thread,
    so callbacks must be thread-safe — the app routes them through
    its event queue).
    """

    def __init__(self, on_show, on_settings, on_quit) -> None:
        self._on_show = on_show
        self._on_settings = on_settings
        self._on_quit = on_quit
        self._indicator = None
        self._pystray_icon = None
        self._glib_context = None
        self.backend: str | None = None

    # -- public -------------------------------------------------------
    @property
    def is_active(self) -> bool:
        return self.backend is not None

    def start(self) -> bool:
        """Create the tray icon. True when a tray icon is showing."""
        system = platform.system()
        if system == "Linux":
            if self._start_appindicator():
                return True
        if self._start_pystray():
            return True
        return False

    def pump(self) -> None:
        """Pump pending GLib events (AppIndicator backend only).

        Called regularly from the Tk event loop (``root.after``).
        Harmless when the backend is pystray or absent.
        """
        if self._glib_context is not None:
            try:
                while self._glib_context.pending():
                    self._glib_context.iteration(False)
            except Exception:
                pass

    def stop(self) -> None:
        if self._indicator is not None:
            try:
                self._indicator.set_status(self._indicator_status_passive())
            except Exception:
                pass
            self._indicator = None
        if self._pystray_icon is not None:
            try:
                self._pystray_icon.stop()
            except Exception:
                pass
            self._pystray_icon = None
        self.backend = None

    # -- AppIndicator (Linux) ------------------------------------------
    @staticmethod
    def _indicator_status_passive():
        try:
            import gi  # noqa: F401

            gi.require_version("AyatanaAppIndicator3", "0.1")
            from gi.repository import AyatanaAppIndicator3

            return AyatanaAppIndicator3.IndicatorStatus.PASSIVE
        except Exception:
            try:
                from gi.repository import AppIndicator3

                return AppIndicator3.IndicatorStatus.PASSIVE
            except Exception:
                return None

    def _start_appindicator(self) -> bool:
        try:
            import gi

            try:
                gi.require_version("AyatanaAppIndicator3", "0.1")
                from gi.repository import AyatanaAppIndicator3 as Indicator
            except (ValueError, ImportError):
                gi.require_version("AppIndicator3", "0.1")
                from gi.repository import AppIndicator3 as Indicator
            from gi.repository import GLib, Gtk
        except Exception:
            return False
        try:
            indicator = Indicator.Indicator.new(
                "ai-translator", "ai-translator",
                Indicator.IndicatorCategory.APPLICATION_STATUS)
            indicator.set_status(Indicator.IndicatorStatus.ACTIVE)
            indicator.set_title("ai-translator")
            menu = Gtk.Menu()
            for label, callback in (
                    ("Show main window", self._on_show),
                    ("Settings", self._on_settings),
                    ("Quit", self._on_quit)):
                item = Gtk.MenuItem(label=label)
                item.connect("activate", lambda _w, cb=callback: cb())
                item.show()
                menu.append(item)
            indicator.set_menu(menu)
            self._indicator = indicator
            self._glib_context = GLib.MainContext.default()
            self.backend = "appindicator"
            return True
        except Exception:
            return False

    # -- pystray (Windows / macOS, or Linux fallback) -------------------
    def _start_pystray(self) -> bool:
        try:
            import pystray
            from PIL import Image, ImageDraw, ImageFont
        except Exception:
            return False
        try:
            image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.rounded_rectangle([4, 4, 60, 60], radius=12, fill=(37, 99, 235, 255))
            try:
                font = ImageFont.truetype("DejaVuSans.ttf", 32)
            except Exception:
                font = ImageFont.load_default()
            draw.text((32, 32), "译", fill=(255, 255, 255, 255),
                      font=font, anchor="mm")
            menu = pystray.Menu(
                pystray.MenuItem("Show main window",
                                 lambda icon, item: self._on_show()),
                pystray.MenuItem("Settings",
                                 lambda icon, item: self._on_settings()),
                pystray.MenuItem("Quit",
                                 lambda icon, item: self._on_quit()),
            )
            icon = pystray.Icon("ai-translator", image, "ai-translator", menu)
            icon.run_detached()
            self._pystray_icon = icon
            self.backend = "pystray"
            return True
        except Exception:
            return False
