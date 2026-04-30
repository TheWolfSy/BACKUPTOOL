import os
import shutil
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from datetime import datetime

SUPPORTED_EXTENSIONS = {".jpg", ".png", ".jpeg", ".pdf", ".gif", ".bmp", ".webp", ".docx", ".xlsx", ".zip", ".rar", ".7z", ".txt", ".rtf"}

class ImageEventHandler(FileSystemEventHandler):
    def __init__(self, processor_callback):
        self.processor_callback = processor_callback
        self.last_processed = {}
        self.debounce_seconds = 2
        self._pending = {}

    def on_created(self, event):
        if not event.is_directory:
            self._handle_file(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._handle_file(event.src_path)

    def _handle_file(self, file_path):
        ext = Path(file_path).suffix.lower()
        if ext in SUPPORTED_EXTENSIONS:
            now = time.time()
            last = self.last_processed.get(file_path, 0)
            if now - last > self.debounce_seconds:
                self.last_processed[file_path] = now
                time.sleep(self.debounce_seconds)
                try:
                    self.processor_callback(file_path)
                except Exception as e:
                    print(f"Watchdog callback error: {e}")

class FileManager:
    def __init__(self, log_callback=None, progress_callback=None, count_callback=None):
        self.log_callback = log_callback or (lambda x: None)
        self.progress_callback = progress_callback or (lambda x, y: None)
        self.count_callback = count_callback or (lambda x: None)
        self.observer = None
        self.monitor_path = ""
        self.delete_after_copy = False
        self.cloud_folder_path = ""

    def log(self, msg):
        self.log_callback(msg)

    def set_delete_after_copy(self, enabled):
        self.delete_after_copy = enabled

    def set_cloud_folder(self, path):
        self.cloud_folder_path = path

    def find_usb_with_marker(self):
        import string
        from ctypes import windll
        drives = []
        bitmask = windll.kernel32.GetLogicalDrives()
        for letter in string.ascii_uppercase:
            if bitmask & 1:
                drives.append(f"{letter}:\\")
            bitmask >>= 1
        for drive in drives:
            marker = Path(drive) / "BACKUP_MARKER.txt"
            if marker.exists():
                return drive
        return None

    def get_usb_status(self):
        return self.find_usb_with_marker() is not None

    def backup_to_usb(self, source_path, usb_path, delete_source=False, backup_folder_name="BACKUP"):
        try:
            dest = Path(usb_path) / backup_folder_name / datetime.now().strftime("%Y-%m-%d")
            dest.mkdir(parents=True, exist_ok=True)
            count = 0
            files_copied = []
            for root, _, files in os.walk(source_path):
                for file in files:
                    src_file = Path(root) / file
                    if src_file.suffix.lower() in SUPPORTED_EXTENSIONS:
                        dest_file = dest / file
                        if dest_file.exists():
                            base = dest_file.stem
                            ext = dest_file.suffix
                            counter = 2
                            while (dest / f"{base}_v{counter}{ext}").exists():
                                counter += 1
                            dest_file = dest / f"{base}_v{counter}{ext}"
                        shutil.copy2(src_file, dest_file)
                        files_copied.append((src_file, dest_file))
                        count += 1
            self.log(f"USB backup complete: {count} files copied to {dest}")
            if delete_source and files_copied:
                for src_file, _ in files_copied:
                    try:
                        src_file.unlink()
                    except:
                        pass
                self.log(f"Deleted {len(files_copied)} files from source after USB backup")
            return True, count
        except Exception as e:
            self.log(f"USB backup failed: {str(e)}")
            return False, 0

    def organize_cloud_folder(self, cloud_path, delete_from_subfolders=False):
        source = Path(cloud_path)
        if not source.exists():
            self.log(f"Cloud folder not found: {cloud_path}")
            return 0

        today = datetime.now().strftime("%Y-%m-%d")
        dest_folder = source / today
        dest_folder.mkdir(exist_ok=True)

        files_to_process = []
        for root, _, files in os.walk(source):
            root_path = Path(root)
            if root_path == dest_folder or root_path == source:
                continue
            for file in files:
                if Path(file).suffix.lower() in SUPPORTED_EXTENSIONS:
                    files_to_process.append(root_path / file)

        total = len(files_to_process)
        self.log(f"Found {total} files to organize in cloud folder")

        count = 0
        for i, src_file in enumerate(files_to_process, 1):
            self.progress_callback(i, total)
            dest_file = dest_folder / src_file.name
            if dest_file.exists():
                base = dest_file.stem
                ext = dest_file.suffix
                counter = 2
                while (dest_folder / f"{base}_v{counter}{ext}").exists():
                    counter += 1
                dest_file = dest_folder / f"{base}_v{counter}{ext}"
            try:
                shutil.copy2(src_file, dest_file)
                if delete_from_subfolders or self.delete_after_copy:
                    src_file.unlink()
                    self.log(f"Moved: {src_file.name} -> {dest_file.name}")
                else:
                    self.log(f"Copied: {src_file.name} -> {dest_file.name}")
                count += 1
            except Exception as e:
                self.log(f"Error processing {src_file.name}: {str(e)}")

        if delete_from_subfolders or self.delete_after_copy:
            self._clean_empty_folders(source, dest_folder)

        self.log(f"Cloud folder organization complete: {count} files processed")
        return count

    def process_files(self, source_path):
        return self.organize_cloud_folder(source_path, self.delete_after_copy)

    def _clean_empty_folders(self, root, exclude):
        for dirpath, dirnames, filenames in os.walk(root, topdown=False):
            dir_path = Path(dirpath)
            if dir_path == root or dir_path == exclude:
                continue
            try:
                if not any(dir_path.iterdir()):
                    dir_path.rmdir()
                    self.log(f"Removed empty folder: {dir_path}")
            except:
                pass

    def start_monitoring(self, path):
        if self.observer:
            self.stop_monitoring()
        self.monitor_path = path
        event_handler = ImageEventHandler(lambda f: self.organize_cloud_folder(path, self.delete_after_copy))
        self.observer = Observer()
        self.observer.schedule(event_handler, path, recursive=True)
        self.observer.start()
        self.log(f"Started monitoring: {path}")

    def stop_monitoring(self):
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None
            self.log("Stopped monitoring")
