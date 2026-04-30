import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QProgressBar, QCheckBox, QSystemTrayIcon,
    QMenu, QFileDialog, QMessageBox, QComboBox, QFrame
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, pyqtSlot
from PyQt6.QtGui import QIcon, QAction, QFont
from datetime import datetime

class WorkerThread(QThread):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, int)
    finished_signal = pyqtSignal(bool, int)
    usb_status_signal = pyqtSignal(bool)

    def __init__(self, file_manager, source_path, usb_path, delete_after_copy, cloud_path, backup_folder_name="BACKUP"):
        super().__init__()
        self.file_manager = file_manager
        self.source_path = source_path
        self.usb_path = usb_path
        self.delete_after_copy = delete_after_copy
        self.cloud_path = cloud_path
        self.backup_folder_name = backup_folder_name

    def run(self):
        try:
            total_count = 0
            self.file_manager.log_callback = lambda msg: self.log_signal.emit(msg)
            self.file_manager.progress_callback = lambda cur, total: self.progress_signal.emit(cur, total)

            if self.usb_path:
                self.usb_status_signal.emit(True)
                self.log_signal.emit("USB detected, starting backup...")
                success, count = self.file_manager.backup_to_usb(self.source_path, self.usb_path, self.delete_after_copy, self.backup_folder_name)
                if success:
                    total_count += count
            else:
                self.log_signal.emit("No USB found, skipping backup")

            count = self.file_manager.organize_cloud_folder(self.cloud_path, self.delete_after_copy)
            total_count += count

            self.finished_signal.emit(True, total_count)
        except Exception as e:
            self.log_signal.emit(f"Error: {str(e)}")
            self.finished_signal.emit(False, 0)

class LEDIndicator(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(16, 16)
        self.setFrameShape(QFrame.Shape.Box)
        self.setLineWidth(1)
        self._color = "red"
        self.update_color()

    def update_color(self):
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {self._color};
                border: 1px solid #555;
                border-radius: 8px;
            }}
        """)

    def set_color(self, color):
        self._color = color
        self.update_color()

class MainWindow(QWidget):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, int)

    def __init__(self, settings, file_manager, scheduler):
        super().__init__()
        self.settings = settings
        self.file_manager = file_manager
        self.scheduler = scheduler
        self.tray_icon = None
        self.worker = None
        self.init_ui()
        self.init_tray()
        self.connect_signals()
        self.load_settings()
        self.log_signal.emit("Application started")
        self.update_usb_status()
        self.update_counter()

    def init_ui(self):
        self.setWindowTitle("Backup Tool - File Organizer")
        self.setMinimumSize(750, 550)

        layout = QVBoxLayout()

        # Top: Path selectors
        top_layout = QVBoxLayout()
        self.source_edit = QLineEdit()
        self.usb_edit = QLineEdit()
        self.usb_edit.setReadOnly(True)

        for label, widget, callback in [
            ("Source Folder:", self.source_edit, self.browse_source),
            ("USB Backup Path:", self.usb_edit, None)
        ]:
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            row.addWidget(widget)
            if callback:
                btn = QPushButton("Browse")
                btn.clicked.connect(callback)
                row.addWidget(btn)
            top_layout.addLayout(row)

        # USB Status with LED
        usb_row = QHBoxLayout()
        usb_row.addWidget(QLabel("USB Status:"))
        self.usb_led = LEDIndicator()
        self.usb_led.set_color("red")
        usb_row.addWidget(self.usb_led)
        self.usb_status_label = QLabel("Disconnected")
        usb_row.addWidget(self.usb_status_label)
        usb_row.addStretch()
        top_layout.addLayout(usb_row)

        # Settings row
        settings_row = QHBoxLayout()

        # Schedule time combo
        settings_row.addWidget(QLabel("Auto-run time:"))
        self.time_combo = QComboBox()
        times = [f"{h:02d}:{m:02d}" for h in range(24) for m in range(0, 60, 30)]
        self.time_combo.addItems(times)
        self.time_combo.setCurrentText("10:00")
        settings_row.addWidget(self.time_combo)

        # Today counter
        settings_row.addWidget(QLabel("Organized today:"))
        self.counter_label = QLabel("0")
        self.counter_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        settings_row.addWidget(self.counter_label)
        settings_row.addStretch()

        top_layout.addLayout(settings_row)

        # Toggles
        toggle_layout = QHBoxLayout()
        self.monitor_check = QCheckBox("Real-time Monitoring")
        self.schedule_check = QCheckBox("Run Daily at")
        self.startup_check = QCheckBox("Run at Windows Startup")
        self.delete_check = QCheckBox("Delete files after copy")
        toggle_layout.addWidget(self.monitor_check)
        toggle_layout.addWidget(self.schedule_check)
        toggle_layout.addWidget(self.startup_check)
        toggle_layout.addWidget(self.delete_check)
        top_layout.addLayout(toggle_layout)

        layout.addLayout(top_layout)

        # Middle: Progress + Log + Status
        mid_layout = QVBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        mid_layout.addWidget(QLabel("Progress:"))
        mid_layout.addWidget(self.progress_bar)

        mid_layout.addWidget(QLabel("Operation Log:"))
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        mid_layout.addWidget(self.log_text)

        self.status_label = QLabel("Status: Idle")
        mid_layout.addWidget(self.status_label)
        layout.addLayout(mid_layout)

        # Bottom: Control buttons
        bottom_layout = QHBoxLayout()
        self.start_btn = QPushButton("Start Now")
        self.save_btn = QPushButton("Save Settings")
        self.exit_btn = QPushButton("Exit")
        bottom_layout.addWidget(self.start_btn)
        bottom_layout.addWidget(self.save_btn)
        bottom_layout.addWidget(self.exit_btn)
        layout.addLayout(bottom_layout)

        self.setLayout(layout)

    def init_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        icon_path = Path(__file__).parent / "icon.ico"
        if icon_path.exists():
            self.tray_icon.setIcon(QIcon(str(icon_path)))
        else:
            self.tray_icon.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_ComputerIcon))

        tray_menu = QMenu()
        open_action = QAction("Open", self)
        run_action = QAction("Run Now", self)
        stop_monitor = QAction("Stop Monitoring", self)
        exit_action = QAction("Exit", self)

        open_action.triggered.connect(self.show)
        run_action.triggered.connect(self.run_now)
        stop_monitor.triggered.connect(self.stop_monitoring)
        exit_action.triggered.connect(self.quit_app)

        tray_menu.addAction(open_action)
        tray_menu.addAction(run_action)
        tray_menu.addAction(stop_monitor)
        tray_menu.addSeparator()
        tray_menu.addAction(exit_action)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()

    def connect_signals(self):
        self.log_signal.connect(self.append_log)
        self.progress_signal.connect(self.update_progress)
        self.start_btn.clicked.connect(self.run_now)
        self.save_btn.clicked.connect(self.save_settings)
        self.exit_btn.clicked.connect(self.close)
        self.monitor_check.stateChanged.connect(self.toggle_monitoring)
        self.schedule_check.stateChanged.connect(self.toggle_scheduling)
        self.startup_check.stateChanged.connect(self.toggle_startup)
        self.delete_check.stateChanged.connect(self.toggle_delete)
        self.time_combo.currentTextChanged.connect(self.update_schedule_time)

        self.file_manager.log_callback = lambda msg: self.log_signal.emit(msg)
        self.file_manager.progress_callback = lambda cur, total: self.progress_signal.emit(cur, total)

    def load_settings(self):
        self.source_edit.setText(self.settings.get("source_path"))
        self.schedule_check.setChecked(self.settings.get("schedule_enabled"))
        self.startup_check.setChecked(self.settings.get("startup_enabled"))
        self.monitor_check.setChecked(self.settings.get("monitor_enabled"))
        self.delete_check.setChecked(self.settings.get("delete_after_copy"))
        time_str = self.settings.get("schedule_time")
        if time_str in [self.time_combo.itemText(i) for i in range(self.time_combo.count())]:
            self.time_combo.setCurrentText(time_str)
        self.update_usb_status()
        self.update_counter()

    def browse_source(self):
        path = QFileDialog.getExistingDirectory(self, "Select Source Folder")
        if path:
            self.source_edit.setText(path)
            self.update_usb_status()

    def update_usb_status(self):
        usb = self.file_manager.find_usb_with_marker()
        self.usb_edit.setText(usb if usb else "No USB with BACKUP_MARKER.txt found")
        is_connected = usb is not None
        self.usb_led.set_color("green" if is_connected else "red")
        self.usb_status_label.setText("Connected" if is_connected else "Disconnected")

    def update_counter(self):
        count = self.settings.get_count()
        self.counter_label.setText(str(count))

    def run_now(self):
        source = self.source_edit.text()
        if not Path(source).exists():
            QMessageBox.warning(self, "Error", "Source path does not exist")
            return

        self.settings.set("source_path", source)
        self.status_label.setText("Status: Running...")
        self.progress_bar.setVisible(True)
        self.start_btn.setEnabled(False)

        usb_path = self.file_manager.find_usb_with_marker()
        delete_after = self.delete_check.isChecked()

        self.worker = WorkerThread(self.file_manager, source, usb_path, delete_after, source, self.settings.get("backup_folder_name"))
        self.worker.log_signal.connect(self.append_log)
        self.worker.progress_signal.connect(self.update_progress)
        self.worker.finished_signal.connect(self.on_worker_finished)
        self.worker.usb_status_signal.connect(self.on_usb_status_update)
        self.worker.start()

    def on_worker_finished(self, success, count):
        self.progress_bar.setVisible(False)
        self.start_btn.setEnabled(True)
        self.status_label.setText(f"Status: Last run {self.get_current_time()}")
        self.settings.set("last_backup", self.get_current_time())
        if success:
            self.settings.increment_count(count)
            self.update_counter()
            self.tray_icon.showMessage(
                "Backup Tool",
                f"File organization complete: {count} files processed",
                QSystemTrayIcon.MessageIcon.Information,
                5000
            )
        else:
            self.tray_icon.showMessage(
                "Backup Tool",
                "File organization failed",
                QSystemTrayIcon.MessageIcon.Warning,
                5000
            )

    def on_usb_status_update(self, connected):
        self.usb_led.set_color("green" if connected else "red")
        self.usb_status_label.setText("Connected" if connected else "Disconnected")

    def toggle_monitoring(self, state):
        enabled = state == Qt.CheckState.Checked.value
        self.settings.set("monitor_enabled", enabled)
        if enabled:
            path = self.source_edit.text()
            if Path(path).exists():
                self.file_manager.start_monitoring(path)
        else:
            self.file_manager.stop_monitoring()

    def toggle_scheduling(self, state):
        enabled = state == Qt.CheckState.Checked.value
        self.settings.set("schedule_enabled", enabled)
        if enabled:
            self.scheduler.update_time(self.time_combo.currentText())
            self.scheduler.start()
        else:
            self.scheduler.stop()

    def toggle_startup(self, state):
        enabled = state == Qt.CheckState.Checked.value
        self.settings.set("startup_enabled", enabled)
        self.scheduler.set_startup(enabled)

    def toggle_delete(self, state):
        enabled = state == Qt.CheckState.Checked.value
        self.settings.set("delete_after_copy", enabled)
        self.file_manager.set_delete_after_copy(enabled)

    def update_schedule_time(self, time_str):
        self.settings.set("schedule_time", time_str)
        if self.schedule_check.isChecked():
            self.scheduler.update_time(time_str)

    def save_settings(self):
        self.settings.set("source_path", self.source_edit.text())
        self.settings.set("schedule_time", self.time_combo.currentText())
        self.settings.set("delete_after_copy", self.delete_check.isChecked())
        QMessageBox.information(self, "Saved", "Settings saved successfully")

    def append_log(self, msg):
        self.log_text.append(msg)

    def update_progress(self, current, total):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)

    def get_current_time(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def closeEvent(self, event):
        if self.tray_icon.isVisible():
            self.hide()
            self.tray_icon.showMessage(
                "Backup Tool",
                "Running in system tray",
                QSystemTrayIcon.MessageIcon.Information,
                2000
            )
            event.ignore()
        else:
            self.quit_app()

    def quit_app(self):
        if self.worker and self.worker.isRunning():
            self.worker.quit()
            self.worker.wait()
        self.file_manager.stop_monitoring()
        self.scheduler.stop()
        self.tray_icon.hide()
        self.close()
        import sys
        sys.exit()

    def stop_monitoring(self):
        self.file_manager.stop_monitoring()
        self.monitor_check.setChecked(False)
