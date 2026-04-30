# Backup Tool - File Organizer

An automated file organization tool that monitors any folder and organizes files automatically by date.

## Features

- Monitors any selected folder for new files (jpg, png, jpeg, pdf, and more)
- Auto-organizes files into YYYY-MM-DD folders
- Detects USB drives with BACKUP_MARKER.txt for full backup
- Runs daily at any configured time (24-hour scheduling)
- Option to run at Windows startup
- Minimizes to system tray

## Requirements

- Python 3.10 or later
- Required libraries (see requirements.txt)

## Installation

1. Clone the repository:
```bash
git clone https://github.com/TheWolfSy/BACKUPTOOL.git
cd BACKUPTOOL
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python main.py
```

## Setup

1. Run: `python main.py`
2. Select your source folder using the Browse button
3. Configure settings in the app (schedule time, backup options, etc.)
4. Enable startup option if needed

## Usage

- **Start Now** - manually run organization
- **Save Settings** - save configuration
- **Exit** - minimizes to tray (closes from tray menu)
- Real-time monitoring starts automatically if enabled

## USB Backup

1. Create `BACKUP_MARKER.txt` on your USB drive
2. Insert USB before running organization
3. Full backup copies to USB before file processing (customizable backup folder name)

## Building Executable

To create an executable (EXE):
```bash
pyinstaller BackupTool.spec
```

Or use Inno Setup to create an installer:
```bash
innosetup.exe BackupTool.iss
```

## License

MIT License
