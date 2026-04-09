from __future__ import annotations

from pathlib import Path

from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStackedWidget,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from core.config_service import ConfigService, ConfigValidationError, RawYamlError
from core.data_service import DataService
from core.log_service import LogEntry, LogService
from core.process_manager import ProcessManager, ProcessSnapshot
from core.settings_service import AppSettings, SettingsService
from core.utils import detect_node_executable, discover_entry_files, open_in_system, safe_load_json
from ui.config_page import ConfigPage
from ui.dashboard_page import DashboardPage
from ui.data_page import DataPage
from ui.log_page import LogPage
from ui.settings_page import SettingsPage


class MainWindow(QMainWindow):
    def __init__(self, settings_service: SettingsService) -> None:
        super().__init__()
        self.settings_service = settings_service
        self.settings = self.settings_service.load()
        self.log_service = LogService()
        self.process_manager = ProcessManager(self.log_service, self)
        self.config_service = ConfigService()
        self.data_service = DataService()
        self.loaded_config: dict[str, object] = {}

        self.setWindowTitle("Zalo Bot Desktop Manager")
        self.resize(1500, 940)
        self.setMinimumSize(1240, 780)

        self.dashboard_page = DashboardPage()
        self.log_page = LogPage(self.log_service, self.settings.max_log_lines)
        self.config_page = ConfigPage()
        self.data_page = DataPage()
        self.settings_page = SettingsPage()

        self._build_ui()
        self._decorate_buttons()
        self._connect_signals()
        self._apply_settings()
        self._reload_config()
        self._refresh_data()
        self.statusBar().showMessage("San sang")

    @property
    def project_dir(self) -> Path:
        return Path(self.settings.project_dir).resolve()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(12)

        header = QLabel("Desktop manager PyQt6 cho bot Zalo Node.js")
        header.setObjectName("windowTitle")
        root_layout.addWidget(header)

        splitter = QSplitter()
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(220)

        items = [
            ("Dashboard", QStyle.StandardPixmap.SP_ComputerIcon),
            ("Logs", QStyle.StandardPixmap.SP_FileDialogDetailedView),
            ("Config", QStyle.StandardPixmap.SP_FileDialogContentsView),
            ("Data", QStyle.StandardPixmap.SP_DriveHDIcon),
            ("Settings", QStyle.StandardPixmap.SP_FileDialogInfoView),
        ]
        for text, icon_name in items:
            item = QListWidgetItem(self.style().standardIcon(icon_name), text)
            self.sidebar.addItem(item)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.dashboard_page)
        self.stack.addWidget(self.log_page)
        self.stack.addWidget(self.config_page)
        self.stack.addWidget(self.data_page)
        self.stack.addWidget(self.settings_page)

        self.sidebar.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.sidebar.setCurrentRow(0)

        splitter.addWidget(self.sidebar)
        splitter.addWidget(self.stack)
        splitter.setSizes([220, 1180])
        root_layout.addWidget(splitter, 1)

        self.status_chip = QLabel("Offline")
        self.status_chip.setObjectName("statusChip")
        self.statusBar().addPermanentWidget(self.status_chip)

    def _decorate_buttons(self) -> None:
        style = self.style()
        self.dashboard_page.start_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.dashboard_page.stop_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_MediaStop))
        self.dashboard_page.restart_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.dashboard_page.kill_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_BrowserStop))
        self.dashboard_page.open_project_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))

    def _connect_signals(self) -> None:
        self.dashboard_page.start_requested.connect(self.process_manager.start)
        self.dashboard_page.stop_requested.connect(self.process_manager.stop)
        self.dashboard_page.restart_requested.connect(self.process_manager.restart)
        self.dashboard_page.kill_requested.connect(self._kill_process)
        self.dashboard_page.open_project_requested.connect(lambda: open_in_system(self.project_dir))

        self.process_manager.snapshot_changed.connect(self._handle_process_snapshot)
        self.process_manager.log_received.connect(self._handle_log_entry)
        self.process_manager.status_message.connect(self.statusBar().showMessage)

        self.config_page.load_requested.connect(self._reload_config)
        self.config_page.save_form_requested.connect(self._save_config_form)
        self.config_page.save_raw_requested.connect(self._save_raw_config)
        self.config_page.reset_requested.connect(self._reload_config)

        self.data_page.refresh_requested.connect(self._refresh_data)
        self.data_page.backup_requested.connect(self._backup_data)
        self.data_page.cleanup_requested.connect(self._cleanup_data)
        self.data_page.open_selected_requested.connect(lambda value: open_in_system(Path(value)))

        self.settings_page.save_requested.connect(self._save_settings)
        self.settings_page.reload_requested.connect(self._reload_settings)
        self.settings_page.detect_requested.connect(self._detect_settings)

    def _apply_settings(self) -> None:
        entry_files = discover_entry_files(self.project_dir)
        if self.settings.entry_file not in entry_files and entry_files:
            self.settings.entry_file = entry_files[0]

        self.process_manager.configure(
            project_dir=self.project_dir,
            node_executable=self.settings.node_executable,
            entry_file=self.settings.entry_file,
            auto_restart=self.settings.auto_restart,
        )
        self.log_page.set_max_entries(self.settings.max_log_lines)
        self.settings_page.load_settings(self.settings, entry_files or [self.settings.entry_file])
        self._apply_theme()

    def _apply_theme(self) -> None:
        self.setStyleSheet(self._dark_stylesheet() if self.settings.dark_theme else self._light_stylesheet())

    def _reload_config(self) -> None:
        try:
            result = self.config_service.load(self.project_dir)
            self.loaded_config = result.data
            self.config_page.load_data(result.data, result.raw_text)
            self.config_page.show_validation("Da tai config thanh cong.", error=False)
        except Exception as error:  # defensive UI boundary
            self.config_page.show_validation(str(error), error=True)
        self._refresh_dashboard_snapshot()

    def _save_config_form(self) -> None:
        try:
            form_data = self.config_page.collect_form_data()
            self.config_service.save_from_form(self.project_dir, form_data)
            self._reload_config()
            self.config_page.show_validation("Da luu config tu form.", error=False)
        except ConfigValidationError as error:
            self.config_page.show_validation(str(error), error=True)
        except Exception as error:
            self.config_page.show_validation(str(error), error=True)

    def _save_raw_config(self) -> None:
        try:
            self.config_service.save_raw(self.project_dir, self.config_page.raw_text())
            self._reload_config()
            self.config_page.show_validation("Da luu raw YAML thanh cong.", error=False)
        except RawYamlError as error:
            self.config_page.show_validation(str(error), error=True)
        except Exception as error:
            self.config_page.show_validation(str(error), error=True)

    def _refresh_data(self) -> None:
        snapshot = self.data_service.collect(self.project_dir)
        self.data_page.set_snapshot(snapshot)

    def _backup_data(self) -> None:
        backup_path = self.data_service.backup(self.project_dir)
        QMessageBox.information(self, "Backup hoan tat", f"Da tao backup tai:\n{backup_path}")

    def _cleanup_data(self) -> None:
        answer = QMessageBox.question(
            self,
            "Xac nhan don cache",
            "Tac vu nay se xoa temp, lam rong log tam va reset message_cache.json. Tiep tuc?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        cleaned = self.data_service.cleanup(self.project_dir)
        self._refresh_data()
        QMessageBox.information(self, "Da don dep", "\n".join(cleaned) if cleaned else "Khong co file nao can don.")

    def _reload_settings(self) -> None:
        self.settings = self.settings_service.load()
        self._apply_settings()
        self._reload_config()
        self._refresh_data()
        self.settings_page.set_message("Da tai lai settings.", error=False)

    def _detect_settings(self) -> None:
        entry_files = discover_entry_files(Path(self.settings_page.project_dir_input.text().strip() or self.project_dir))
        self.settings_page.node_input.setText(detect_node_executable())
        self.settings_page.entry_combo.clear()
        self.settings_page.entry_combo.addItems(entry_files or ["index.js"])
        self.settings_page.set_message("Da detect lai Node va entry file.", error=False)

    def _save_settings(self) -> None:
        settings = self.settings_page.collect_settings()
        project_dir = Path(settings.project_dir)

        if not project_dir.exists():
            self.settings_page.set_message("Thu muc project khong ton tai.", error=True)
            return
        if not settings.entry_file:
            self.settings_page.set_message("Entry file khong duoc de trong.", error=True)
            return
        if not (project_dir / settings.entry_file).exists():
            self.settings_page.set_message("Khong tim thay entry file trong project.", error=True)
            return

        self.settings = settings
        self.settings_service.save(settings)
        self._apply_settings()
        self._reload_config()
        self._refresh_data()
        self.settings_page.set_message("Da luu settings.", error=False)

    def _kill_process(self) -> None:
        answer = QMessageBox.question(
            self,
            "Kill process",
            "Ban chac chan muon kill process ngay lap tuc?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.process_manager.kill()

    def _handle_process_snapshot(self, snapshot: ProcessSnapshot) -> None:
        warnings = self._build_dashboard_warnings()
        self.dashboard_page.update_snapshot(snapshot, warnings)
        self.status_chip.setText(snapshot.status)
        self._set_status_chip_color(snapshot.status)

    def _refresh_dashboard_snapshot(self) -> None:
        self._handle_process_snapshot(self.process_manager.snapshot())

    def _handle_log_entry(self, entry: LogEntry) -> None:
        self.log_page.add_entry(entry)

    def _build_dashboard_warnings(self) -> list[str]:
        warnings: list[str] = []
        if not (self.project_dir / "config.yml").exists():
            warnings.append("Thieu file config.yml")

        account_file = str(self.loaded_config.get("account_file") or "account.json")
        account_path = self.project_dir / account_file
        if not account_path.exists():
            warnings.append(f"Thieu file session: {account_file}")

        cookie_file = "cookie.json"
        try:
            if account_path.exists():
                cookie_file = str(safe_load_json(account_path).get("cookie") or "cookie.json")
        except Exception:
            warnings.append("account.json khong hop le")

        if not (self.project_dir / cookie_file).exists():
            warnings.append(f"Thieu cookie file: {cookie_file}")

        if not self.settings.node_executable:
            warnings.append("Chua cau hinh Node executable")

        if not (self.project_dir / self.settings.entry_file).exists():
            warnings.append(f"Khong tim thay entry file: {self.settings.entry_file}")

        return warnings

    def _set_status_chip_color(self, status: str) -> None:
        color = {
            "Running": "#15803d",
            "Starting": "#2563eb",
            "Restarting": "#d97706",
            "Error": "#dc2626",
            "Stopping": "#9a3412",
        }.get(status, "#475569")
        self.status_chip.setStyleSheet(f"background:{color}; color:white; padding:6px 12px; border-radius:12px;")

    def _light_stylesheet(self) -> str:
        return """
        QMainWindow, QWidget { background:#f3efe7; color:#1f2937; font-family:'Segoe UI'; font-size:13px; }
        #windowTitle { font-size:26px; font-weight:700; color:#111827; }
        #sidebar { background:#fffaf2; border:1px solid #e5ded1; border-radius:18px; padding:8px; }
        #sidebar::item { padding:12px 14px; border-radius:12px; margin:2px 0px; }
        #sidebar::item:selected { background:#0f766e; color:white; font-weight:600; }
        #statusCard { background:#fffaf2; border:1px solid #e7ddcf; border-radius:18px; }
        #statusCardTitle { color:#6b7280; font-size:12px; }
        #statusCardValue { font-size:24px; font-weight:700; color:#111827; }
        #statusCardNote, #infoLine { color:#4b5563; }
        QPushButton { background:#0f766e; color:white; border:none; border-radius:12px; padding:10px 16px; font-weight:600; }
        QPushButton:hover { background:#0b5f59; }
        QPushButton:disabled { background:#9ca3af; color:#f8fafc; }
        QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QTableWidget, QComboBox { background:white; border:1px solid #d3c7b7; border-radius:12px; padding:8px; }
        #logViewer, #stderrViewer { background:#0f172a; color:#f8fafc; border:1px solid #334155; border-radius:14px; }
        #warningBox { background:#fff7ed; border:1px solid #fdba74; border-radius:14px; color:#9a3412; }
        #validationLabel { font-weight:600; }
        """

    def _dark_stylesheet(self) -> str:
        return """
        QMainWindow, QWidget { background:#0f172a; color:#e5e7eb; font-family:'Segoe UI'; font-size:13px; }
        #windowTitle { font-size:26px; font-weight:700; color:#f8fafc; }
        #sidebar { background:#111827; border:1px solid #334155; border-radius:18px; padding:8px; }
        #sidebar::item { padding:12px 14px; border-radius:12px; margin:2px 0px; }
        #sidebar::item:selected { background:#0f766e; color:white; font-weight:600; }
        #statusCard { background:#111827; border:1px solid #334155; border-radius:18px; }
        #statusCardTitle { color:#94a3b8; font-size:12px; }
        #statusCardValue { font-size:24px; font-weight:700; color:#f8fafc; }
        #statusCardNote, #infoLine { color:#cbd5e1; }
        QPushButton { background:#0f766e; color:white; border:none; border-radius:12px; padding:10px 16px; font-weight:600; }
        QPushButton:hover { background:#14b8a6; }
        QPushButton:disabled { background:#334155; color:#94a3b8; }
        QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QTableWidget, QComboBox { background:#111827; border:1px solid #334155; border-radius:12px; padding:8px; color:#e5e7eb; }
        #logViewer, #stderrViewer { background:#020617; color:#f8fafc; border:1px solid #334155; border-radius:14px; }
        #warningBox { background:#3f1d0f; border:1px solid #fb923c; border-radius:14px; color:#fdba74; }
        #validationLabel { font-weight:600; }
        """

    def closeEvent(self, event: QCloseEvent) -> None:  # type: ignore[override]
        if not self.process_manager.is_running():
            event.accept()
            return
        answer = QMessageBox.question(
            self,
            "Thoat ung dung",
            "Bot dang chay. Ban muon dung bot va thoat khong?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.process_manager.stop()
            event.accept()
            return
        event.ignore()
