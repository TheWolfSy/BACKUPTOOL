Backup Tool - File Organizer
=============================

Features:
- Monitors any folder for new images (jpg, png, jpeg, pdf)
- Auto-organizes files into YYYY-MM-DD folders
- Detects USB with BACKUP_MARKER.txt for full backup
- Runs daily at any configured time (24-hour scheduling)
- Option to run at Windows startup
- Minimizes to system tray

Setup:
1. Run: python main.py
2. Select your source folder using the Browse button
3. Configure settings in the app
4. Enable startup option if needed

Requirements:
- Python 3.10+
- Install dependencies: pip install -r requirements.txt

Usage:
- "Start Now" - manually run organization
- "Save Settings" - save configuration
- "Exit" - minimizes to tray (closes from tray menu)
- Real-time monitoring starts automatically if enabled

USB Backup:
- Create BACKUP_MARKER.txt on your USB drive
- Insert USB before running organization
- Full backup copies to USB before file processing
