"""Window Tracker - Main Entry Point.

A background application that tracks active window usage time.
Runs in the system tray with a dashboard for viewing statistics.
"""

import sys
import threading
import ctypes
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import pystray
from PIL import Image, ImageDraw
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTimer

from tracker.storage import Storage
from tracker.window_tracker import WindowTracker
from dashboard.main_window import DashboardWindow

# Mutex for single instance
MUTEX_NAME = "Global\\WindowTrackerSingleInstance"


def create_icon() -> Image.Image:
    """Create a simple icon for the system tray."""
    # Create a simple clock-like icon
    width = 64
    height = 64
    image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Draw a circle
    margin = 4
    draw.ellipse(
        [margin, margin, width - margin, height - margin],
        fill=(66, 133, 244, 255),
        outline=(33, 66, 122, 255),
        width=2
    )

    # Draw clock hands
    center = width // 2
    draw.line([center, center, center, center - 20], fill=(255, 255, 255, 255), width=3)
    draw.line([center, center, center + 15, center], fill=(255, 255, 255, 255), width=2)

    return image


class WindowTrackerApp:
    """Main application class managing tracker and UI."""

    def __init__(self):
        self.storage = Storage()
        self.tracker = WindowTracker(self.storage)
        self.qt_app = None
        self.dashboard_window = None
        self.tray_icon = None
        self._setup_tray()

    def _setup_tray(self):
        """Setup the system tray icon."""
        icon = create_icon()

        self.tray_icon = pystray.Icon(
            "window_tracker",
            icon,
            "Window Tracker",
            menu=pystray.Menu(
                pystray.MenuItem("Open Dashboard", self._show_dashboard, default=True),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(
                    lambda text: "Resume" if self.tracker.is_paused() else "Pause",
                    self._toggle_pause
                ),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Exit", self._quit)
            )
        )

    def _show_dashboard(self):
        """Show or focus the dashboard window."""
        if self.dashboard_window is None or not self.dashboard_window.isVisible():
            # Start Qt app in main thread if not running
            if self.qt_app is None:
                self.qt_app = QApplication.instance()
                if self.qt_app is None:
                    self.qt_app = QApplication(sys.argv)
                    self.qt_app.setStyle('Fusion')
                    self.qt_app.setQuitOnLastWindowClosed(False)

            self.dashboard_window = DashboardWindow(self.storage, self.tracker)
            self.dashboard_window.show()
        else:
            self.dashboard_window.raise_()
            self.dashboard_window.activateWindow()

    def _toggle_pause(self):
        """Toggle pause/resume tracking."""
        if self.tracker.is_paused():
            self.tracker.resume()
            self.tray_icon.title = "Window Tracker (Running)"
        else:
            self.tracker.pause()
            self.tray_icon.title = "Window Tracker (Paused)"

    def _quit(self):
        """Quit the application."""
        self.tracker.stop()
        if self.tray_icon:
            self.tray_icon.stop()
        if self.qt_app:
            self.qt_app.quit()

    def run(self):
        """Run the application."""
        # Start the tracker
        self.tracker.start()

        # Run the tray icon (blocks until stopped)
        self.tray_icon.run()


def main():
    """Main entry point."""
    # Single instance check using Windows mutex
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
    last_error = ctypes.windll.kernel32.GetLastError()

    if last_error == 183:  # ERROR_ALREADY_EXISTS
        # Another instance is already running
        print("Window Tracker is already running. Check the system tray.")
        ctypes.windll.user32.MessageBoxW(
            None,
            "Window Tracker is already running.\nCheck the system tray icon.",
            "Window Tracker",
            0x40  # MB_ICONINFORMATION
        )
        return

    try:
        app = WindowTrackerApp()
        app.run()
    finally:
        # Release mutex on exit
        ctypes.windll.kernel32.ReleaseMutex(mutex)
        ctypes.windll.kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    main()