# Window Tracker

A Windows application that tracks your active window usage time and displays statistics in a dashboard.

## Features

- **Background Tracking**: Runs in the system tray, tracking which windows you use
- **Time Statistics**: See how much time you spend on each application
- **Dashboard**: PyQt6-based GUI with tables showing daily and weekly breakdowns
- **Auto-refresh**: Dashboard updates every 5 seconds

## Installation

### Requirements

- Python 3.8+
- Windows OS

### Install Dependencies

```bash
pip install -r requirements.txt
```

## Usage

### Run from Source

```bash
python main.py
```

This will:
1. Start the tracker in the background
2. Show a system tray icon
3. Double-click the tray icon to open the dashboard

### Build Executable

```bash
python build.py
```

The executable will be created in `dist/WindowTracker.exe`.

## Dashboard

The dashboard shows:
- **Time by Application**: A table of all tracked apps with time and percentage
- **Daily Breakdown**: Time spent per app for each day of the week

Use the dropdown to switch between:
- Today
- Last 7 Days
- Last 30 Days

## System Tray Menu

Right-click the tray icon to:
- **Open Dashboard**: Show the statistics window
- **Pause/Resume**: Temporarily pause tracking
- **Exit**: Close the application

## Data Storage

Tracking data is stored in:
```
%APPDATA%\WindowTracker\tracking.db
```

This is a SQLite database that can be queried with any SQLite client.

## License

MIT License