import json
import os
from pathlib import Path
from datetime import datetime

DEFAULT_SETTINGS = {
    "source_path": "",
    "usb_backup_path": "",
    "schedule_enabled": True,
    "startup_enabled": False,
    "monitor_enabled": True,
    "last_backup": "",
    "schedule_time": "10:00",
    "delete_after_copy": False,
    "cloud_folder_path": "",
    "backup_folder_name": "BACKUP",
    "today_count": 0,
    "last_count_date": ""
}

class SettingsManager:
    def __init__(self, settings_file="settings.json"):
        self.settings_file = settings_file
        self.settings = self.load()

    def load(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    settings = {**DEFAULT_SETTINGS, **data}
                    self._check_new_day(settings)
                    return settings
            except:
                pass
        return DEFAULT_SETTINGS.copy()

    def _check_new_day(self, settings):
        today = datetime.now().strftime("%Y-%m-%d")
        if settings.get("last_count_date") != today:
            settings["today_count"] = 0
            settings["last_count_date"] = today
            self._save(settings)

    def save(self):
        self._save(self.settings)

    def _save(self, settings):
        with open(self.settings_file, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)

    def get(self, key):
        return self.settings.get(key, DEFAULT_SETTINGS.get(key))

    def set(self, key, value):
        self.settings[key] = value
        self.save()

    def increment_count(self, count):
        today = datetime.now().strftime("%Y-%m-%d")
        if self.settings.get("last_count_date") != today:
            self.settings["today_count"] = 0
            self.settings["last_count_date"] = today
        self.settings["today_count"] = self.settings.get("today_count", 0) + count
        self.save()

    def get_count(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if self.settings.get("last_count_date") != today:
            self.settings["today_count"] = 0
            self.settings["last_count_date"] = today
            self.save()
        return self.settings.get("today_count", 0)
