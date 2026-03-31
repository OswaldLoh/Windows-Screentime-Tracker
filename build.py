"""Build script to package Window Tracker as an executable."""

import PyInstaller.__main__
import os
import sys
from pathlib import Path

# Get the project directory
project_dir = Path(__file__).parent.absolute()


def build_exe():
    """Build the executable using PyInstaller."""
    PyInstaller.__main__.run([
        str(project_dir / 'main.py'),
        '--name=WindowTracker',
        '--onefile',
        '--windowed',  # No console window
        '--icon=NONE',  # We'll use the tray icon
        '--add-data', f'{project_dir / "tracker"};tracker',
        '--add-data', f'{project_dir / "dashboard"};dashboard',
        '--hidden-import=win32gui',
        '--hidden-import=win32process',
        '--hidden-import=psutil',
        '--hidden-import=PIL',
        '--hidden-import=pystray',
        '--hidden-import=PyQt6',
        '--hidden-import=PyQt6.QtCore',
        '--hidden-import=PyQt6.QtWidgets',
        '--hidden-import=PyQt6.QtGui',
        '--clean',
        '--noconfirm',
        f'--distpath={project_dir / "dist"}',
        f'--workpath={project_dir / "build"}',
    ])


if __name__ == '__main__':
    print("Building Window Tracker executable...")
    print(f"Project directory: {project_dir}")

    # Create build and dist directories
    (project_dir / 'build').mkdir(exist_ok=True)
    (project_dir / 'dist').mkdir(exist_ok=True)

    build_exe()

    print("\nBuild complete!")
    print(f"Executable location: {project_dir / 'dist' / 'WindowTracker.exe'}")