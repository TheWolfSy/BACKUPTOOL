import sys
from PyQt6.QtWidgets import QApplication
from settings_manager import SettingsManager
from file_manager import FileManager
from scheduler import SchedulerManager
from ui_components import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    settings = SettingsManager()
    file_manager = FileManager()

    window = MainWindow(settings, file_manager, None)

    scheduler = SchedulerManager(lambda: window.run_now(), settings)
    window.scheduler = scheduler
    file_manager.scheduler = scheduler

    window.show()

    # Start monitoring if enabled
    if settings.get("monitor_enabled"):
        path = settings.get("source_path")
        from pathlib import Path
        if Path(path).exists():
            file_manager.start_monitoring(path)

    # Start scheduler if enabled
    if settings.get("schedule_enabled"):
        scheduler.start()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
