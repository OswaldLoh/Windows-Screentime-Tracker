"""Windows API window tracking."""

import threading
import time
from datetime import datetime
from typing import Callable, Optional
from dataclasses import dataclass

try:
    import win32gui
    import win32process
    import psutil
except ImportError:
    win32gui = None
    win32process = None
    psutil = None

from .storage import Storage, Session


@dataclass
class WindowInfo:
    """Information about an active window."""
    process_name: str
    window_title: str
    process_id: int


class WindowTracker:
    """Tracks active windows and records time spent."""

    def __init__(self, storage: Storage, poll_interval: float = 1.0):
        self.storage = storage
        self.poll_interval = poll_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._paused = False
        self._current_session_start: Optional[datetime] = None
        self._current_window: Optional[WindowInfo] = None
        self._on_window_change: Optional[Callable[[WindowInfo], None]] = None

    def set_on_window_change(self, callback: Callable[[WindowInfo], None]):
        """Set callback for window changes."""
        self._on_window_change = callback

    def get_active_window(self) -> Optional[WindowInfo]:
        """Get information about the currently active window."""
        if win32gui is None:
            return None

        try:
            hwnd = win32gui.GetForegroundWindow()
            if hwnd == 0:
                return None

            window_title = win32gui.GetWindowText(hwnd)

            _, process_id = win32process.GetWindowThreadProcessId(hwnd)

            # Get process name using psutil
            try:
                process = psutil.Process(process_id)
                process_name = process.name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                process_name = f"PID_{process_id}"

            return WindowInfo(
                process_name=process_name,
                window_title=window_title,
                process_id=process_id
            )
        except Exception:
            return None

    def _tracking_loop(self):
        """Main tracking loop."""
        while self._running:
            if not self._paused:
                window_info = self.get_active_window()

                if window_info is not None:
                    # Check if window changed
                    if self._current_window is None or \
                       self._current_window.process_name != window_info.process_name:

                        # Save previous session if exists
                        if self._current_window is not None and self._current_session_start is not None:
                            self._save_session()

                        # Start new session
                        self._current_window = window_info
                        self._current_session_start = datetime.now()

                        if self._on_window_change:
                            self._on_window_change(window_info)

            time.sleep(self.poll_interval)

    def _save_session(self):
        """Save the current session to storage."""
        if self._current_window is None or self._current_session_start is None:
            return

        end_time = datetime.now()
        duration = (end_time - self._current_session_start).total_seconds()

        # Only save if duration is meaningful
        if duration < 0.5:
            return

        session = Session(
            id=None,
            process_name=self._current_window.process_name,
            window_title=self._current_window.window_title,
            start_time=self._current_session_start,
            end_time=end_time,
            duration=duration
        )

        self.storage.save_session(session)

    def start(self):
        """Start tracking."""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._tracking_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop tracking."""
        if not self._running:
            return

        self._running = False
        self._save_session()  # Save any in-progress session

        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

    def pause(self):
        """Pause tracking."""
        self._paused = True
        self._save_session()
        self._current_window = None
        self._current_session_start = None

    def resume(self):
        """Resume tracking."""
        self._paused = False

    def is_paused(self) -> bool:
        """Check if tracking is paused."""
        return self._paused

    def is_running(self) -> bool:
        """Check if tracker is running."""
        return self._running