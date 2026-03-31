"""PyQt6 Dashboard for Window Tracker."""

import sys
from datetime import datetime, timedelta
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel,
    QPushButton, QComboBox, QDateEdit, QGroupBox, QSplitter, QFrame
)
from PyQt6.QtCore import Qt, QTimer, QDate
from PyQt6.QtGui import QFont, QColor

from tracker.storage import Storage
from tracker.window_tracker import WindowTracker


def format_duration(seconds: float) -> str:
    """Format seconds into human-readable string."""
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds / 3600)
        minutes = int((seconds % 3600) / 60)
        return f"{hours}h {minutes}m"


class DashboardWindow(QMainWindow):
    """Main dashboard window showing tracking statistics."""

    def __init__(self, storage: Storage, tracker: Optional[WindowTracker] = None):
        super().__init__()
        self.storage = storage
        self.tracker = tracker
        self.setWindowTitle("Window Tracker Dashboard")
        self.setMinimumSize(900, 700)

        self._init_ui()
        self._setup_refresh_timer()
        self.refresh_data()

    def _init_ui(self):
        """Initialize the user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # Live Activity Section (at the top)
        self._create_live_activity_section(main_layout)

        # Header
        header_layout = QHBoxLayout()
        title_label = QLabel("Window Activity Statistics")
        title_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        # Refresh button
        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_data)
        header_layout.addWidget(refresh_btn)

        main_layout.addLayout(header_layout)

        # Time filter
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("View:"))

        self.time_filter = QComboBox()
        self.time_filter.addItems(["Today", "Last 7 Days", "Last 30 Days"])
        self.time_filter.currentIndexChanged.connect(self.refresh_data)
        filter_layout.addWidget(self.time_filter)

        filter_layout.addStretch()
        main_layout.addLayout(filter_layout)

        # Create splitter for resizable sections
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Today's stats table
        today_group = QGroupBox("Time by Application")
        today_layout = QVBoxLayout(today_group)

        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(3)
        self.stats_table.setHorizontalHeaderLabels(["Application", "Time", "Percentage"])
        self.stats_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.stats_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.stats_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.stats_table.setAlternatingRowColors(True)
        self.stats_table.setSortingEnabled(True)
        today_layout.addWidget(self.stats_table)

        splitter.addWidget(today_group)

        # Weekly breakdown table
        weekly_group = QGroupBox("Daily Breakdown")
        weekly_layout = QVBoxLayout(weekly_group)

        self.weekly_table = QTableWidget()
        self.weekly_table.setColumnCount(8)
        self.weekly_table.setHorizontalHeaderLabels(
            ["App", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        )
        self.weekly_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, 8):
            self.weekly_table.horizontalHeader().setSectionResizeMode(
                i, QHeaderView.ResizeMode.ResizeToContents
            )
        self.weekly_table.setAlternatingRowColors(True)
        weekly_layout.addWidget(self.weekly_table)

        splitter.addWidget(weekly_group)

        # Set splitter proportions
        splitter.setSizes([300, 300])

        main_layout.addWidget(splitter)

        # Total time label
        self.total_label = QLabel("Total tracked today: 0m")
        self.total_label.setFont(QFont("Segoe UI", 12))
        main_layout.addWidget(self.total_label)

    def _create_live_activity_section(self, parent_layout: QVBoxLayout):
        """Create the live activity monitoring section."""
        live_group = QGroupBox("Current Activity")
        live_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #4CAF50;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #4CAF50;
            }
        """)
        live_layout = QVBoxLayout(live_group)

        # Status row
        status_layout = QHBoxLayout()

        self.status_indicator = QLabel("●")
        self.status_indicator.setStyleSheet("color: #4CAF50; font-size: 16px;")
        status_layout.addWidget(self.status_indicator)

        self.status_label = QLabel("Tracking Active")
        self.status_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        status_layout.addWidget(self.status_label)

        status_layout.addStretch()

        self.timer_label = QLabel("00:00:00")
        self.timer_label.setFont(QFont("Consolas", 14))
        self.timer_label.setStyleSheet("color: #2196F3;")
        status_layout.addWidget(self.timer_label)

        live_layout.addLayout(status_layout)

        # Application name
        self.app_name_label = QLabel("No active window")
        self.app_name_label.setFont(QFont("Segoe UI", 12))
        self.app_name_label.setStyleSheet("color: #333;")
        live_layout.addWidget(self.app_name_label)

        # Window title
        self.window_title_label = QLabel("")
        self.window_title_label.setFont(QFont("Segoe UI", 9))
        self.window_title_label.setStyleSheet("color: #666;")
        self.window_title_label.setWordWrap(True)
        live_layout.addWidget(self.window_title_label)

        parent_layout.addWidget(live_group)

    def _setup_refresh_timer(self):
        """Setup auto-refresh timer."""
        # Stats refresh every 5 seconds
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_data)
        self.refresh_timer.start(5000)

        # Live activity refresh every second
        self.live_timer = QTimer()
        self.live_timer.timeout.connect(self._update_live_activity)
        self.live_timer.start(1000)

    def _update_live_activity(self):
        """Update the live activity display."""
        if self.tracker is None:
            return

        # Update status
        if self.tracker.is_paused():
            self.status_indicator.setStyleSheet("color: #FF9800; font-size: 16px;")
            self.status_label.setText("Tracking Paused")
            self.status_label.setStyleSheet("color: #FF9800;")
        elif self.tracker.is_running():
            self.status_indicator.setStyleSheet("color: #4CAF50; font-size: 16px;")
            self.status_label.setText("Tracking Active")
            self.status_label.setStyleSheet("color: #4CAF50;")
        else:
            self.status_indicator.setStyleSheet("color: #9E9E9E; font-size: 16px;")
            self.status_label.setText("Not Running")
            self.status_label.setStyleSheet("color: #9E9E9E;")

        # Update current window info
        current_window = self.tracker._current_window
        session_start = self.tracker._current_session_start

        if current_window:
            self.app_name_label.setText(f"📌 {current_window.process_name}")
            self.window_title_label.setText(f"Window: {current_window.window_title[:80]}{'...' if len(current_window.window_title) > 80 else ''}")
        else:
            self.app_name_label.setText("No active window detected")
            self.window_title_label.setText("")

        # Update elapsed time
        if session_start:
            elapsed = (datetime.now() - session_start).total_seconds()
            hours = int(elapsed // 3600)
            minutes = int((elapsed % 3600) // 60)
            seconds = int(elapsed % 60)
            self.timer_label.setText(f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        else:
            self.timer_label.setText("00:00:00")

    def refresh_data(self):
        """Refresh all data from storage."""
        self._refresh_today_stats()
        self._refresh_weekly_stats()

    def _refresh_today_stats(self):
        """Refresh today's statistics table."""
        filter_index = self.time_filter.currentIndex()

        if filter_index == 0:  # Today
            stats = self.storage.get_today_stats()
        elif filter_index == 1:  # Last 7 days
            today = datetime.now().date()
            start = datetime.combine(today - timedelta(days=6), datetime.min.time())
            end = datetime.combine(today, datetime.max.time())
            stats = self.storage.get_stats_range(start, end)
        else:  # Last 30 days
            today = datetime.now().date()
            start = datetime.combine(today - timedelta(days=29), datetime.min.time())
            end = datetime.combine(today, datetime.max.time())
            stats = self.storage.get_stats_range(start, end)

        # Calculate total
        total_time = sum(s['total_duration'] for s in stats)

        # Update table
        self.stats_table.setRowCount(len(stats))
        for row, stat in enumerate(stats):
            app_item = QTableWidgetItem(stat['process_name'])
            time_item = QTableWidgetItem(format_duration(stat['total_duration']))

            pct = (stat['total_duration'] / total_time * 100) if total_time > 0 else 0
            pct_item = QTableWidgetItem(f"{pct:.1f}%")

            self.stats_table.setItem(row, 0, app_item)
            self.stats_table.setItem(row, 1, time_item)
            self.stats_table.setItem(row, 2, pct_item)

        # Update total label
        if filter_index == 0:
            self.total_label.setText(f"Total tracked today: {format_duration(total_time)}")
        elif filter_index == 1:
            self.total_label.setText(f"Total tracked (7 days): {format_duration(total_time)}")
        else:
            self.total_label.setText(f"Total tracked (30 days): {format_duration(total_time)}")

    def _refresh_weekly_stats(self):
        """Refresh weekly breakdown table."""
        daily_data = self.storage.get_daily_breakdown(7)

        # Get all unique apps
        all_apps = set()
        for day_data in daily_data.values():
            all_apps.update(day_data.keys())

        # Sort apps by total time
        app_totals = {}
        for app in all_apps:
            total = sum(
                day_data.get(app, 0)
                for day_data in daily_data.values()
            )
            app_totals[app] = total

        sorted_apps = sorted(app_totals.keys(), key=lambda a: app_totals[a], reverse=True)

        # Get day names for columns
        today = datetime.now().date()
        day_names = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            day_names.append(day.strftime("%a"))

        # Update horizontal header
        self.weekly_table.setHorizontalHeaderLabels(
            ["App"] + day_names
        )

        # Populate table
        self.weekly_table.setRowCount(len(sorted_apps))
        for row, app in enumerate(sorted_apps[:20]):  # Top 20 apps
            app_item = QTableWidgetItem(app)
            self.weekly_table.setItem(row, 0, app_item)

            for col, (day_str, day_data) in enumerate(
                sorted(daily_data.items(), reverse=True)[:7]
            ):
                time_val = day_data.get(app, 0)
                # Show minutes for brevity
                mins = int(time_val / 60)
                time_item = QTableWidgetItem(f"{mins}m" if mins > 0 else "-")
                time_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.weekly_table.setItem(row, col + 1, time_item)

    def closeEvent(self, event):
        """Handle window close - stop timers but don't quit app."""
        self.refresh_timer.stop()
        self.live_timer.stop()
        event.accept()


def run_dashboard(storage: Storage, tracker: Optional[WindowTracker] = None):
    """Run the dashboard application."""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    window = DashboardWindow(storage, tracker)
    window.show()

    return app.exec()