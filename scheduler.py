import schedule
import time
import threading
import winreg
import sys
from pathlib import Path

class SchedulerManager:
    def __init__(self, run_callback, settings_manager):
        self.run_callback = run_callback
        self.settings = settings_manager
        self.running = False
        self.thread = None
        self._update_schedule()

    def _update_schedule(self):
        schedule.clear()
        if self.settings.get("schedule_enabled"):
            time_str = self.settings.get("schedule_time")
            schedule.every().day.at(time_str).do(self.run_callback)

    def start(self):
        if self.running:
            return
        self.running = True
        self._update_schedule()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        schedule.clear()

    def update_time(self, time_str):
        self.settings.set("schedule_time", time_str)
        if self.running:
            self._update_schedule()

    def _run_loop(self):
        while self.running:
            schedule.run_pending()
            time.sleep(30)

    @staticmethod
    def set_startup(enabled):
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        app_name = "BackupTool"
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
            if enabled:
                exe = sys.executable
                script = Path(__file__).parent / "main.py"
                value = f'"{exe}" "{script}"'
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, value)
            else:
                try:
                    winreg.DeleteValue(key, app_name)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
            return True
        except Exception as e:
            print(f"Startup registry error: {e}")
            return False
