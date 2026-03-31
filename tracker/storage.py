"""SQLite storage for window tracking sessions."""

import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class Session:
    id: Optional[int]
    process_name: str
    window_title: str
    start_time: datetime
    end_time: datetime
    duration: float  # in seconds


class Storage:
    """Handles all database operations for window tracking."""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            # Store in user's AppData folder
            appdata = os.environ.get('APPDATA', os.path.expanduser('~'))
            app_dir = os.path.join(appdata, 'WindowTracker')
            os.makedirs(app_dir, exist_ok=True)
            db_path = os.path.join(app_dir, 'tracking.db')

        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize database tables."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                process_name TEXT NOT NULL,
                window_title TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                duration REAL NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_start_time ON sessions(start_time)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_process_name ON sessions(process_name)
        ''')

        conn.commit()
        conn.close()

    def save_session(self, session: Session) -> int:
        """Save a session to the database."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO sessions (process_name, window_title, start_time, end_time, duration)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            session.process_name,
            session.window_title,
            session.start_time.isoformat(),
            session.end_time.isoformat(),
            session.duration
        ))

        session_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return session_id

    def get_today_stats(self) -> List[Dict]:
        """Get time spent per app today."""
        today = datetime.now().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        end_of_day = datetime.combine(today, datetime.max.time())

        return self.get_stats_range(start_of_day, end_of_day)

    def get_week_stats(self) -> List[Dict]:
        """Get time spent per app for the last 7 days."""
        today = datetime.now().date()
        start = datetime.combine(today - timedelta(days=6), datetime.min.time())
        end = datetime.combine(today, datetime.max.time())

        return self.get_stats_range(start, end)

    def get_stats_range(self, start: datetime, end: datetime) -> List[Dict]:
        """Get aggregated time per app in a date range."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT process_name, SUM(duration) as total_duration
            FROM sessions
            WHERE start_time >= ? AND start_time <= ?
            GROUP BY process_name
            ORDER BY total_duration DESC
        ''', (start.isoformat(), end.isoformat()))

        results = []
        for row in cursor.fetchall():
            results.append({
                'process_name': row['process_name'],
                'total_duration': row['total_duration']
            })

        conn.close()
        return results

    def get_daily_breakdown(self, days: int = 7) -> Dict[str, Dict[str, float]]:
        """Get time per app per day for the last N days."""
        conn = self._get_connection()
        cursor = conn.cursor()

        result = {}
        today = datetime.now().date()

        for i in range(days):
            day = today - timedelta(days=i)
            start = datetime.combine(day, datetime.min.time())
            end = datetime.combine(day, datetime.max.time())

            cursor.execute('''
                SELECT process_name, SUM(duration) as total_duration
                FROM sessions
                WHERE start_time >= ? AND start_time <= ?
                GROUP BY process_name
            ''', (start.isoformat(), end.isoformat()))

            day_data = {}
            for row in cursor.fetchall():
                day_data[row['process_name']] = row['total_duration']

            result[day.isoformat()] = day_data

        conn.close()
        return result

    def get_all_apps(self) -> List[str]:
        """Get list of all tracked apps."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT DISTINCT process_name FROM sessions ORDER BY process_name
        ''')

        apps = [row['process_name'] for row in cursor.fetchall()]
        conn.close()
        return apps

    def clear_all(self):
        """Clear all tracking data."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM sessions')
        conn.commit()
        conn.close()