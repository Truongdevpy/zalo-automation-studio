from __future__ import annotations

import json
import logging
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from PyQt6.QtCore import QThreadPool, Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QTableWidget,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from core.account_service import AccountService, SessionProfile
from core.account_cache_service import AccountCacheService
from core.app_logging import build_application_logger
from core.app_paths import AppPaths
from core.async_task import FunctionTask
from core.audit_log_service import AuditLogService
from core.bulk_job_service import BulkJob, BulkJobService
from core.config_service import ConfigService, ConfigValidationError, RawYamlError
from core.data_service import DataService
from core.event_monitor_service import EventMonitorService
from core.execution_policy import BatchAssessment, ExecutionPolicy, assess_batch_operation
from core.friend_service import FriendService
from core.group_admin_service import GroupAdminService
from core.group_service import GroupService
from core.integration_service import IntegrationService, IntegrationSettings
from core.integrations.base_adapter import AdapterResponse, BaseAdapter
from core.integrations.webhook_adapter import WebhookEvent
from core.localization import vi
from core.log_service import LogEntry, LogLevel, LogService
from core.message_service import MessageService
from core.process_manager import ProcessManager, ProcessSnapshot
from core.qr_login_service import QrLoginService
from core.settings_service import AppSettings, SettingsService
from core.utils import detect_node_executable, discover_entry_files, inspect_node_runtime, open_in_system, safe_load_json, strip_ansi_sequences
from core.zca_bridge_service import ZcaBridgeService
from ui.config_page import ConfigPage
from ui.dashboard_page import DashboardPage
from ui.data_page import DataPage
from ui.group_tools_page import GroupToolsPage
from ui.integration_page import IntegrationPage
from ui.log_page import LogPage
from ui.modules import (
    AccountsPage,
    AdvancedPage,
    EventsPage,
    FriendsPage,
    GroupAdminPage,
    GroupsPage,
    MessagesPage,
    UtilitiesPage,
)
from ui.settings_page import SettingsPage

ACCOUNT_CACHEABLE_METHODS = {
    "fetchAccountInfo",
    "getOwnId",
    "getAliasList",
    "getAllGroups",
    "getAllFriends",
}


class MainWindow(QMainWindow):
    webhook_event_received = pyqtSignal(object)

    def __init__(self, settings_service: SettingsService) -> None:
        super().__init__()
        self.app_root = Path(__file__).resolve().parent
        self.settings_service = settings_service
        self.settings = self.settings_service.load()
        self.app_paths = AppPaths.from_settings(self.settings, self.app_root)
        self.python_logger = build_application_logger(self.app_paths.log_dir, level=logging.DEBUG)
        self.node_runtime_info = inspect_node_runtime(self.settings.node_executable)
        self.log_service = LogService()
        self.process_manager = ProcessManager(self.log_service, self)
        self.config_service = ConfigService()
        self.data_service = DataService()
        self.group_service = GroupService()
        self.zca_bridge_service = ZcaBridgeService(self.project_dir)
        self.account_service = AccountService(
            self.app_paths.profiles_file,
            self.project_dir,
            self.zca_bridge_service,
        )
        self.account_cache_service = AccountCacheService(self.app_paths.data_dir / "account_cache")
        self.message_service = MessageService(self.zca_bridge_service)
        self.friend_service = FriendService(self.zca_bridge_service)
        self.group_admin_service = GroupAdminService(self.zca_bridge_service)
        self.bulk_job_service = BulkJobService()
        self.event_monitor_service = EventMonitorService(self.zca_bridge_service.events_bridge_path, self)
        self.qr_login_service = QrLoginService(self.project_dir / "node_bridge" / "zca_qr_login_bridge.js", self)
        self.audit_log_service = AuditLogService(self.app_paths.audit_db_path)
        self.session_profiles: list[SessionProfile] = []
        self.integration_service = IntegrationService(self.app_paths.integration_settings_file)
        self.integration_settings = self.integration_service.load()
        self.webhook_adapter = self.integration_service.build_webhook_adapter(self.integration_settings)
        self.webhook_runtime_url = self.webhook_adapter.webhook_url()
        self.thread_pool = QThreadPool(self)
        self.thread_pool.setMaxThreadCount(max(self.settings.max_workers, 1))
        self.loaded_config: dict[str, object] = {}
        self.page_registry: dict[str, tuple[str, QWidget, str | None]] = {}
        self._bulk_cancel_requested = False

        self.setWindowTitle("Bảng Điều Khiển Vận Hành Zalo")
        self.resize(1700, 980)
        self.setMinimumSize(1360, 820)

        self.dashboard_page = DashboardPage()
        self.log_page = LogPage(self.log_service, self.settings.max_log_lines)
        self.config_page = ConfigPage()
        self.data_page = DataPage()
        self.group_tools_page = GroupToolsPage()
        self.integration_page = IntegrationPage()
        self.settings_page = SettingsPage()
        self.accounts_page = AccountsPage()
        self.messages_page = MessagesPage()
        self.friends_page = FriendsPage()
        self.groups_page = GroupsPage()
        self.group_admin_page = GroupAdminPage()
        self.utilities_page = UtilitiesPage()
        self.events_page = EventsPage()
        self.advanced_page = AdvancedPage()

        self._build_ui()
        self._localize_static_ui()
        self._decorate_buttons()
        self._connect_signals()
        self._apply_settings()
        self._reload_profiles()
        self._reload_config()
        self._refresh_data()
        self._refresh_group_tools()
        self._reload_integrations()
        self._show_status_message("San sang")

    @property
    def project_dir(self) -> Path:
        return Path(self.settings.project_dir).resolve()

    def _build_navigation(self) -> None:
        self.page_registry = {
            "accounts": ("Tài khoản Zalo", self.accounts_page, None),
            "messages_phone": ("Nhắn tin", self.messages_page, "phone"),
            "messages_friends": ("Nhắn tin", self.messages_page, "friends"),
            "messages_groups": ("Nhắn tin", self.messages_page, "groups"),
            "messages_classified": ("Nhắn tin", self.messages_page, "classified"),
            "messages_group_members": ("Nhắn tin", self.messages_page, "group_members"),
            "friends_phone": ("Kết bạn", self.friends_page, "phone"),
            "friends_group_members": ("Kết bạn", self.friends_page, "group_members"),
            "friends_suggested": ("Kết bạn", self.friends_page, "suggested"),
            "friends_incoming": ("Kết bạn", self.friends_page, "incoming"),
            "friends_outgoing": ("Kết bạn", self.friends_page, "outgoing"),
            "groups_search_links": ("Nhóm", self.groups_page, "search_links"),
            "groups_interact_links": ("Nhóm", self.groups_page, "interact_links"),
            "groups_join": ("Nhóm", self.groups_page, "join_group"),
            "groups_invite_friends": ("Nhóm", self.groups_page, "invite_friends"),
            "groups_invite_phones": ("Nhóm", self.groups_page, "invite_phones"),
            "groups_invite_members": ("Nhóm", self.groups_page, "invite_members"),
            "groups_approve_members": ("Nhóm", self.groups_page, "approve_members"),
            "groups_leave": ("Nhóm", self.groups_page, "leave_group"),
            "utilities_check_phone": ("Tiện ích", self.utilities_page, "check_phone"),
            "dashboard": ("Tổng quan", self.dashboard_page, None),
            "system_logs": ("Nhật ký hệ thống", self.log_page, None),
            "group_tools": ("Seeding group", self.group_tools_page, None),
            "group_admin": ("Quản trị nhóm", self.group_admin_page, None),
            "events": ("Realtime events", self.events_page, None),
            "advanced": ("Advanced zca-js", self.advanced_page, None),
            "config": ("Cấu hình", self.config_page, None),
            "data": ("Dữ liệu", self.data_page, None),
            "integration": ("Tích hợp OA/ZNS", self.integration_page, None),
            "settings": ("Cài đặt", self.settings_page, None),
        }

        self.nav_tree.clear()
        root_items: list[tuple[str, list[tuple[str, str]]]] = [
            ("Tài khoản Zalo", [("accounts", "Tài khoản Zalo")]),
            ("Nhắn tin", [
                ("messages_phone", "Theo số điện thoại"),
                ("messages_friends", "Theo bạn bè"),
                ("messages_groups", "Theo nhóm"),
                ("messages_classified", "Theo thể phân loại"),
                ("messages_group_members", "Theo thành viên nhóm"),
            ]),
            ("Kết bạn", [
                ("friends_phone", "Theo số điện thoại"),
                ("friends_group_members", "Theo thành viên nhóm"),
                ("friends_suggested", "Kết bạn theo gợi ý"),
                ("friends_incoming", "Xác nhận kết bạn"),
                ("friends_outgoing", "Thu hồi lời mời kết bạn"),
            ]),
            ("Nhóm", [
                ("groups_search_links", "Tìm kiếm link nhóm zalo"),
                ("groups_interact_links", "Tương tác link nhóm"),
                ("groups_join", "Tham gia nhóm"),
                ("groups_invite_friends", "Mời bạn bè vào nhóm"),
                ("groups_invite_phones", "Mời số điện thoại vào nhóm"),
                ("groups_invite_members", "Mời thành viên nhóm khác"),
                ("groups_approve_members", "Phê duyệt thành viên nhóm"),
                ("groups_leave", "Rời nhóm"),
            ]),
            ("Tiện ích", [("utilities_check_phone", "Check SĐT liên kết zalo")]),
            ("Hệ thống", [("dashboard", "Tổng quan"), ("system_logs", "Nhật ký hệ thống"), ("config", "Cấu hình"), ("settings", "Cài đặt")]),
        ]
        for root_title, children in root_items:
            root_item = QTreeWidgetItem([root_title])
            root_item.setExpanded(True)
            self.nav_tree.addTopLevelItem(root_item)
            for key, title in children:
                child = QTreeWidgetItem([title])
                child.setData(0, Qt.ItemDataRole.UserRole, key)
                root_item.addChild(child)
        self.nav_tree.expandAll()

    def _handle_navigation_selection(self, item: QTreeWidgetItem) -> None:
        key = str(item.data(0, Qt.ItemDataRole.UserRole) or "")
        if key:
            self._open_workspace_page(key)

    def _open_workspace_page(self, key: str) -> None:
        if key not in self.page_registry:
            return
        _title, widget, mode = self.page_registry[key]
        if mode and hasattr(widget, "set_view_mode"):
            widget.set_view_mode(mode)
        self.workspace_stack.setCurrentWidget(widget)

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(4, 4, 4, 4)
        root_layout.setSpacing(4)

        self.title_label = QLabel("Bảng Điều Khiển Vận Hành Zalo")
        self.title_label.setObjectName("windowTitle")

        self.project_label = QLabel("Cấu hình chung   Cú pháp nhắn tin   Tiện ích   Liên hệ")
        self.project_label.setObjectName("infoLine")

        title_row = QHBoxLayout()
        title_row.setContentsMargins(6, 2, 6, 2)
        title_row.addWidget(self.title_label)
        title_row.addStretch(1)
        root_layout.addLayout(title_row)
        root_layout.addWidget(self.project_label)

        top_bar = QWidget()
        top_bar.setObjectName("topBar")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(8, 4, 8, 4)
        top_layout.setSpacing(6)

        self.top_start_button = QPushButton("Start bot")
        self.top_stop_button = QPushButton("Stop bot")
        self.top_restart_button = QPushButton("Restart")
        self.top_open_button = QPushButton("Mo project")
        self.top_refresh_profiles_button = QPushButton("Tai lai profiles")
        self.top_refresh_data_button = QPushButton("Refresh data")

        for button in [
            self.top_start_button,
            self.top_stop_button,
            self.top_restart_button,
            self.top_open_button,
            self.top_refresh_profiles_button,
            self.top_refresh_data_button,
        ]:
            top_layout.addWidget(button)
        top_layout.addStretch(1)
        root_layout.addWidget(top_bar)

        splitter = QSplitter()
        self.nav_tree = QTreeWidget()
        self.nav_tree.setObjectName("navTree")
        self.nav_tree.setHeaderHidden(True)
        self.nav_tree.setMinimumWidth(180)
        self.nav_tree.setMaximumWidth(220)
        self.nav_tree.itemClicked.connect(self._handle_navigation_selection)

        self.workspace_stack = QStackedWidget()
        self.workspace_stack.setObjectName("workspaceStack")
        for widget in [
            self.accounts_page,
            self.messages_page,
            self.friends_page,
            self.groups_page,
            self.utilities_page,
            self.dashboard_page,
            self.log_page,
            self.group_tools_page,
            self.group_admin_page,
            self.events_page,
            self.advanced_page,
            self.config_page,
            self.data_page,
            self.integration_page,
            self.settings_page,
        ]:
            self.workspace_stack.addWidget(widget)

        splitter.addWidget(self.nav_tree)
        splitter.addWidget(self.workspace_stack)
        splitter.setSizes([190, 1480])
        root_layout.addWidget(splitter, 1)

        self.status_chip = QLabel(vi("Offline"))
        self.status_chip.setObjectName("statusChip")
        self.statusBar().addPermanentWidget(self.status_chip)
        self._build_navigation()
        self._open_workspace_page("messages_phone")

    def _decorate_buttons(self) -> None:
        style = self.style()
        self.dashboard_page.start_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.dashboard_page.stop_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_MediaStop))
        self.dashboard_page.restart_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.dashboard_page.kill_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_BrowserStop))
        self.dashboard_page.open_project_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        self.top_start_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.top_stop_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_MediaStop))
        self.top_restart_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.top_open_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        self.top_refresh_profiles_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.top_refresh_data_button.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_BrowserReload))

    def _localize_static_ui(self) -> None:
        roots: list[QWidget] = [
            self,
            self.dashboard_page,
            self.log_page,
            self.config_page,
            self.data_page,
            self.group_tools_page,
            self.integration_page,
            self.settings_page,
            self.accounts_page,
            self.messages_page,
            self.friends_page,
            self.groups_page,
            self.group_admin_page,
            self.utilities_page,
            self.events_page,
            self.advanced_page,
        ]

        def translate_tree_item(item: QTreeWidgetItem) -> None:
            item.setText(0, vi(item.text(0)))
            for index in range(item.childCount()):
                translate_tree_item(item.child(index))

        for index in range(self.nav_tree.topLevelItemCount()):
            translate_tree_item(self.nav_tree.topLevelItem(index))

        for root in roots:
            for widget in [root, *root.findChildren(QWidget)]:
                if isinstance(widget, QLabel):
                    if widget.objectName() != "statusChip":
                        widget.setText(vi(widget.text()))
                elif isinstance(widget, (QPushButton, QCheckBox)):
                    widget.setText(vi(widget.text()))
                elif isinstance(widget, QGroupBox):
                    widget.setTitle(vi(widget.title()))
                elif isinstance(widget, QLineEdit):
                    widget.setPlaceholderText(vi(widget.placeholderText()))
                elif isinstance(widget, (QPlainTextEdit, QTextEdit)):
                    try:
                        widget.setPlaceholderText(vi(widget.placeholderText()))
                    except AttributeError:
                        pass
                elif isinstance(widget, QComboBox):
                    for item_index in range(widget.count()):
                        widget.setItemText(item_index, vi(widget.itemText(item_index)))
                elif isinstance(widget, QTabWidget):
                    for item_index in range(widget.count()):
                        widget.setTabText(item_index, vi(widget.tabText(item_index)))
                elif isinstance(widget, QTableWidget):
                    for item_index in range(widget.columnCount()):
                        header_item = widget.horizontalHeaderItem(item_index)
                        if header_item is not None:
                            header_item.setText(vi(header_item.text()))

    def _connect_signals(self) -> None:
        self.dashboard_page.start_requested.connect(self.process_manager.start)
        self.dashboard_page.stop_requested.connect(self.process_manager.stop)
        self.dashboard_page.restart_requested.connect(self.process_manager.restart)
        self.dashboard_page.kill_requested.connect(self._kill_process)
        self.dashboard_page.open_project_requested.connect(lambda: open_in_system(self.project_dir))
        self.top_start_button.clicked.connect(self.process_manager.start)
        self.top_stop_button.clicked.connect(self.process_manager.stop)
        self.top_restart_button.clicked.connect(self.process_manager.restart)
        self.top_open_button.clicked.connect(lambda: open_in_system(self.project_dir))
        self.top_refresh_profiles_button.clicked.connect(self._reload_profiles)
        self.top_refresh_data_button.clicked.connect(self._refresh_data)

        self.process_manager.snapshot_changed.connect(self._handle_process_snapshot)
        self.process_manager.log_received.connect(self._handle_log_entry)
        self.process_manager.status_message.connect(self._show_status_message)

        self.config_page.load_requested.connect(self._reload_config)
        self.config_page.save_form_requested.connect(self._save_config_form)
        self.config_page.save_raw_requested.connect(self._save_raw_config)
        self.config_page.reset_requested.connect(self._reload_config)

        self.data_page.refresh_requested.connect(self._refresh_data)
        self.data_page.backup_requested.connect(self._backup_data)
        self.data_page.cleanup_requested.connect(self._cleanup_data)
        self.data_page.open_selected_requested.connect(lambda value: open_in_system(Path(value)))

        self.group_tools_page.refresh_requested.connect(self._refresh_group_tools)
        self.group_tools_page.join_selected_requested.connect(self._join_selected_group_links)
        self.group_tools_page.send_message_requested.connect(self._send_message_to_selected_groups)
        self.group_tools_page.load_template_requested.connect(self._load_group_message_template)
        self.group_tools_page.save_template_requested.connect(self._save_group_message_template)
        self.group_tools_page.open_path_requested.connect(lambda value: open_in_system(self.project_dir / value))

        self.settings_page.save_requested.connect(self._save_settings)
        self.settings_page.reload_requested.connect(self._reload_settings)
        self.settings_page.detect_requested.connect(self._detect_settings)

        self.integration_page.load_requested.connect(self._reload_integrations)
        self.integration_page.save_requested.connect(self._save_integrations)
        self.integration_page.test_official_requested.connect(self._test_official_connection)
        self.integration_page.refresh_token_requested.connect(self._refresh_official_token)
        self.integration_page.test_community_requested.connect(self._test_community_connection)
        self.integration_page.explorer_run_requested.connect(self._run_api_explorer)
        self.integration_page.start_webhook_requested.connect(self._start_webhook_listener)
        self.integration_page.stop_webhook_requested.connect(self._stop_webhook_listener)
        self.integration_page.send_zns_requested.connect(self._send_zns_template)
        self.webhook_event_received.connect(self._handle_webhook_event)

        self.accounts_page.save_profiles_requested.connect(self._save_account_profiles)
        self.accounts_page.import_session_requested.connect(self._import_session_profile)
        self.accounts_page.export_session_requested.connect(self._export_session_profile)
        self.accounts_page.qr_login_requested.connect(self._start_qr_login)
        self.accounts_page.reload_profiles_requested.connect(self._reload_profiles)
        self.accounts_page.context_action_requested.connect(self._handle_account_context_action)
        self.messages_page.execute_requested.connect(lambda profile, method, args: self._execute_bridge_call(profile, method, args, self.messages_page))
        self.friends_page.execute_requested.connect(lambda profile, method, args: self._execute_bridge_call(profile, method, args, self.friends_page))
        self.groups_page.execute_requested.connect(lambda profile, method, args: self._execute_bridge_call(profile, method, args, self.groups_page))
        self.messages_page.cache_requested.connect(lambda profile, method, _args: self._show_cached_workspace_results(profile, method, self.messages_page))
        self.friends_page.cache_requested.connect(lambda profile, method, _args: self._show_cached_workspace_results(profile, method, self.friends_page))
        self.groups_page.cache_requested.connect(lambda profile, method, _args: self._show_cached_workspace_results(profile, method, self.groups_page))
        self.group_admin_page.execute_requested.connect(lambda profile, method, args: self._execute_bridge_call(profile, method, args, self.group_admin_page))
        self.utilities_page.execute_requested.connect(lambda profile, method, args: self._execute_bridge_call(profile, method, args, self.utilities_page))
        self.advanced_page.execute_requested.connect(lambda profile, method, args: self._execute_bridge_call(profile, method, args, self.advanced_page))
        self.advanced_page.run_bulk_requested.connect(self._run_bulk_jobs)
        self.advanced_page.cancel_bulk_requested.connect(self._cancel_bulk_jobs)
        self.events_page.start_requested.connect(self._start_event_monitor)
        self.events_page.stop_requested.connect(self._stop_event_monitor)
        self.event_monitor_service.event_received.connect(self._handle_event_monitor_payload)
        self.event_monitor_service.stderr_received.connect(self.events_page.append_stderr)
        self.event_monitor_service.stderr_received.connect(lambda message: self._log_desktop_event("DEBUG", f"listener stderr: {message}"))
        self.event_monitor_service.status_changed.connect(self._handle_event_monitor_status)
        self.qr_login_service.qr_received.connect(self._handle_qr_login_image)
        self.qr_login_service.status_changed.connect(self._handle_qr_login_status)
        self.qr_login_service.completed.connect(self._handle_qr_login_completed)
        self.qr_login_service.failed.connect(self._handle_qr_login_failed)

    def _apply_settings(self) -> None:
        self.app_paths = AppPaths.from_settings(self.settings, self.app_root)
        self.python_logger = build_application_logger(self.app_paths.log_dir, level=logging.DEBUG)
        self.audit_log_service = AuditLogService(self.app_paths.audit_db_path)
        entry_files = discover_entry_files(self.project_dir)
        if self.settings.entry_file not in entry_files and entry_files:
            self.settings.entry_file = entry_files[0]

        self.node_runtime_info = inspect_node_runtime(self.settings.node_executable)
        self.process_manager.configure(
            project_dir=self.project_dir,
            node_executable=self.settings.node_executable,
            entry_file=self.settings.entry_file,
            auto_restart=self.settings.auto_restart,
        )
        self.thread_pool.setMaxThreadCount(max(self.settings.max_workers, 1))
        self.zca_bridge_service.project_dir = self.project_dir
        self.account_service.storage_path = self.app_paths.profiles_file
        self.account_service.project_dir = self.project_dir
        self.integration_service.storage_path = self.app_paths.integration_settings_file
        self.event_monitor_service.bridge_path = self.zca_bridge_service.events_bridge_path
        self.qr_login_service.bridge_path = self.project_dir / "node_bridge" / "zca_qr_login_bridge.js"
        self.log_page.set_max_entries(self.settings.max_log_lines)
        self.settings_page.load_settings(self.settings, entry_files or [self.settings.entry_file])
        self.project_label.setText(vi(f"Project: {self.project_dir} | Data: {self.app_paths.data_dir} | Logs: {self.app_paths.log_dir}"))
        self._refresh_integration_capabilities()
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
        QMessageBox.information(self, vi("Backup hoan tat"), vi(f"Da tao backup tai:\n{backup_path}"))

    def _cleanup_data(self) -> None:
        answer = QMessageBox.question(
            self,
            vi("Xac nhan don cache"),
            vi("Tac vu nay se xoa temp, lam rong log tam va reset message_cache.json. Tiep tuc?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        cleaned = self.data_service.cleanup(self.project_dir)
        self._refresh_data()
        QMessageBox.information(
            self,
            vi("Da don dep"),
            vi("\n".join(cleaned) if cleaned else "Khong co file nao can don."),
        )

    def _refresh_group_tools(self) -> None:
        links = self.group_service.collect_links(self.project_dir)
        groups = self.group_service.collect_joined_groups(self.project_dir)
        self.group_tools_page.set_links(links)
        self.group_tools_page.set_groups(groups)
        self._load_group_message_template()
        self.group_tools_page.set_send_status(f"Da tai {len(groups)} nhom da tham gia.", error=False)

    def _load_group_message_template(self) -> None:
        content = self.group_service.load_message_template(self.project_dir)
        self.group_tools_page.set_message_template(content)
        self.group_tools_page.set_send_status("Da tai noidung.txt.", error=False)

    def _save_group_message_template(self) -> None:
        self.group_service.save_message_template(self.project_dir, self.group_tools_page.message_text())
        self.group_tools_page.set_send_status("Da luu noidung.txt.", error=False)
        self._log_desktop_event("INFO", "Da luu noidung.txt tu Group Tools.")

    def _current_execution_policy(self) -> ExecutionPolicy:
        return ExecutionPolicy(
            confirmation_threshold=self.settings.batch_confirm_threshold,
            session_operation_limit=self.settings.session_operation_limit,
            dry_run=self.settings.dry_run,
        )

    def _prepare_batch_operation(
        self,
        *,
        category: str,
        operation: str,
        profile_name: str,
        item_count: int,
        payload: dict[str, Any] | list[Any],
        summary: str,
    ) -> BatchAssessment | None:
        policy = self._current_execution_policy()
        assessment = assess_batch_operation(operation, item_count, policy)

        if not assessment.is_allowed:
            self._record_audit_event(
                category=category,
                operation=operation,
                profile_name=profile_name,
                item_count=item_count,
                status="blocked",
                summary=summary,
                payload=payload,
                warnings=assessment.warnings,
                dry_run=policy.dry_run,
            )
            self._show_status_message("Tac vu bi chan vi vuot nguong an toan.")
            return None

        if assessment.requires_confirmation:
            detail_lines = [summary, "", *assessment.warnings, "", "Ban co muon tiep tuc?"]
            answer = QMessageBox.question(
                self,
                vi("Xac nhan tac vu hang loat"),
                vi("\n".join(line for line in detail_lines if line)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                self._record_audit_event(
                    category=category,
                    operation=operation,
                    profile_name=profile_name,
                    item_count=item_count,
                    status="cancelled",
                    summary=f"User huy tac vu: {summary}",
                    payload=payload,
                    warnings=assessment.warnings,
                    dry_run=policy.dry_run,
                )
                return None

        return assessment

    def _record_audit_event(
        self,
        *,
        category: str,
        operation: str,
        profile_name: str,
        item_count: int,
        status: str,
        summary: str,
        payload: dict[str, Any] | list[Any],
        warnings: list[str] | None = None,
        dry_run: bool = False,
    ) -> None:
        self.audit_log_service.record_event(
            category=category,
            operation=operation,
            profile_name=profile_name,
            item_count=item_count,
            status=status,
            summary=summary,
            payload=payload,
            warnings=warnings or [],
            dry_run=dry_run,
        )

    def _join_selected_group_links(self) -> None:
        links = self.group_tools_page.selected_links()
        if not links:
            self.group_tools_page.set_join_status("Hay chon it nhat 1 link de tham gia.", error=True)
            return

        assessment = self._prepare_batch_operation(
            category="group_tools",
            operation="join_links",
            profile_name="Default",
            item_count=len(links),
            payload={"links": links},
            summary=f"Tac vu tham gia {len(links)} link nhom duoc chon.",
        )
        if assessment is None:
            self.group_tools_page.set_join_status("Tac vu da bi huy hoac vuot nguong an toan.", error=True)
            return
        if self.settings.dry_run:
            message = f"Dry-run: se tham gia {len(links)} link nhom."
            self.group_tools_page.set_join_status(message, error=False)
            self.group_tools_page.append_activity(message)
            self._record_audit_event(
                category="group_tools",
                operation="join_links",
                profile_name="Default",
                item_count=len(links),
                status="dry_run",
                summary=message,
                payload={"links": links},
                warnings=assessment.warnings,
                dry_run=True,
            )
            return

        self.group_tools_page.set_join_status("Dang tham gia cac link da chon...", error=False)

        def handle_result(result: dict[str, Any]) -> None:
            self._refresh_group_tools()
            summary = str(result.get("summary") or "Hoan tat join link.")
            results = result.get("results") or []
            lines = [summary]
            for item in results[:20]:
                status = str(item.get("status") or "-")
                link = str(item.get("link") or "-")
                error = str(item.get("error") or "")
                name = str(item.get("name") or "")
                extra = f" | {name}" if name else ""
                detail = f"- {status}: {link}{extra}"
                if error:
                    detail += f" | {error}"
                lines.append(detail)
            if len(results) > 20:
                lines.append(f"... va {len(results) - 20} dong khac")
            self.group_tools_page.set_join_status(summary, error=not bool(result.get("ok", False)))
            self.group_tools_page.append_activity("\n".join(lines))
            self._record_audit_event(
                category="group_tools",
                operation="join_links",
                profile_name="Default",
                item_count=len(links),
                status="success" if bool(result.get("ok", False)) else "error",
                summary=summary,
                payload={"links": links, "result_count": len(results)},
                warnings=assessment.warnings,
                dry_run=False,
            )
            self._log_desktop_event("INFO" if result.get("ok", False) else "WARN", f"Join link batch: {summary}")

        self._run_background(
            "group_join_links",
            lambda: self.group_service.join_links(self.settings.node_executable, self.project_dir, links),
            handle_result,
            lambda message: self.group_tools_page.set_join_status(message, error=True),
        )

    def _send_message_to_selected_groups(self) -> None:
        group_ids = self.group_tools_page.selected_group_ids()
        message = self.group_tools_page.message_text().strip()
        if not group_ids:
            self.group_tools_page.set_send_status("Hay chon it nhat 1 group de gui tin.", error=True)
            return
        if not message:
            self.group_tools_page.set_send_status("Noi dung gui group khong duoc de trong.", error=True)
            return

        assessment = self._prepare_batch_operation(
            category="group_tools",
            operation="send_group_message",
            profile_name="Default",
            item_count=len(group_ids),
            payload={"group_ids": group_ids, "message_length": len(message)},
            summary=f"Tac vu gui tin vao {len(group_ids)} group da chon.",
        )
        if assessment is None:
            self.group_tools_page.set_send_status("Tac vu da bi huy hoac vuot nguong an toan.", error=True)
            return
        if self.settings.dry_run:
            message_text = f"Dry-run: se gui mot noi dung dai {len(message)} ky tu vao {len(group_ids)} group."
            self.group_tools_page.set_send_status(message_text, error=False)
            self.group_tools_page.append_activity(message_text)
            self._record_audit_event(
                category="group_tools",
                operation="send_group_message",
                profile_name="Default",
                item_count=len(group_ids),
                status="dry_run",
                summary=message_text,
                payload={"group_ids": group_ids, "message_length": len(message)},
                warnings=assessment.warnings,
                dry_run=True,
            )
            return

        self.group_tools_page.set_send_status("Dang gui tin vao cac group da chon...", error=False)

        def handle_result(result: dict[str, Any]) -> None:
            summary = str(result.get("summary") or "Hoan tat gui group.")
            results = result.get("results") or []
            lines = [summary]
            for item in results[:20]:
                status = str(item.get("status") or "-")
                group_id = str(item.get("groupId") or "-")
                error = str(item.get("error") or "")
                detail = f"- {status}: {group_id}"
                if error:
                    detail += f" | {error}"
                lines.append(detail)
            if len(results) > 20:
                lines.append(f"... va {len(results) - 20} dong khac")
            self.group_tools_page.set_send_status(summary, error=not bool(result.get("ok", False)))
            self.group_tools_page.append_activity("\n".join(lines))
            self._record_audit_event(
                category="group_tools",
                operation="send_group_message",
                profile_name="Default",
                item_count=len(group_ids),
                status="success" if bool(result.get("ok", False)) else "error",
                summary=summary,
                payload={"group_ids": group_ids, "message_length": len(message), "result_count": len(results)},
                warnings=assessment.warnings,
                dry_run=False,
            )
            self._log_desktop_event("INFO" if result.get("ok", False) else "WARN", f"Send group batch: {summary}")

        self._run_background(
            "group_send_message",
            lambda: self.group_service.send_group_message(self.settings.node_executable, self.project_dir, group_ids, message),
            handle_result,
            lambda message_text: self.group_tools_page.set_send_status(message_text, error=True),
        )

    def _reload_profiles(self) -> None:
        self.session_profiles = self.account_service.load_profiles()
        self.accounts_page.load_profiles(self.session_profiles)
        for page in [
            self.messages_page,
            self.friends_page,
            self.groups_page,
            self.group_admin_page,
            self.utilities_page,
            self.events_page,
            self.advanced_page,
        ]:
            page.load_profiles(self.session_profiles)
        self.accounts_page.set_status(f"Da tai {len(self.session_profiles)} profile.", error=False)

    def _save_account_profiles(self) -> None:
        profiles = self.accounts_page.collect_profiles()
        self.account_service.save_profiles(profiles)
        self._reload_profiles()
        self._log_desktop_event("INFO", f"Da luu {len(profiles)} profile zca-js.")

    def _import_session_profile(self) -> None:
        account_path_text, cookie_path_text = self.accounts_page.choose_import_files()
        if not account_path_text or not cookie_path_text:
            return
        profile_name = self.accounts_page.selected_profile_name() or f"Profile {len(self.session_profiles) + 1}"
        try:
            imported = self.account_service.import_session(
                profile_name,
                Path(account_path_text),
                Path(cookie_path_text),
            )
        except Exception as error:
            self.accounts_page.set_status(str(error), error=True)
            return
        profiles = [profile for profile in self.session_profiles if profile.name != imported.name]
        profiles.append(imported)
        self.account_service.save_profiles(profiles)
        self._reload_profiles()
        self.accounts_page.set_status(f"Da import session cho {imported.name}.", error=False)

    def _export_session_profile(self) -> None:
        profile = self._resolve_profile(self.accounts_page.selected_profile_name())
        directory = self.accounts_page.choose_export_directory()
        if not directory:
            return
        try:
            exported = self.account_service.export_session(profile, Path(directory))
        except Exception as error:
            self.accounts_page.set_status(str(error), error=True)
            return
        self.accounts_page.set_status(f"Da export session ra {exported}.", error=False)
        open_in_system(exported)

    def _resolve_profile(self, profile_name: str) -> SessionProfile:
        for profile in self.session_profiles:
            if profile.name == profile_name:
                return profile
        if self.session_profiles:
            return self.session_profiles[0]
        return SessionProfile(name="Default", account_file="account.json")

    def _start_qr_login(self, profile_name: str) -> None:
        profile = self._resolve_profile(profile_name)
        self.accounts_page.select_profile(profile.name)
        self.accounts_page.clear_qr_image()
        self.accounts_page.set_qr_running(True)
        self.accounts_page.set_status(f"Dang khoi tao QR login cho {profile.name}...", error=False)
        try:
            self.qr_login_service.start(
                self.settings.node_executable,
                self.project_dir,
                asdict(self.account_service.build_bridge_profile(profile)),
            )
        except Exception as error:
            self.accounts_page.set_qr_running(False)
            self.accounts_page.set_status(str(error), error=True)

    def _stop_qr_login(self) -> None:
        self.qr_login_service.stop()
        self.accounts_page.clear_qr_image()
        self.accounts_page.set_qr_running(False)

    def _handle_qr_login_image(self, qr_path: str, _raw_image: str) -> None:
        self.accounts_page.set_qr_image(qr_path)
        self.accounts_page.set_qr_running(True)
        self.accounts_page.set_status("Da nhan QR. Hay mo app Zalo va quet ma.", error=False)
        self._log_desktop_event("INFO", f"QR login image updated: {qr_path}")

    def _handle_qr_login_status(self, message: str) -> None:
        if "xac thuc" in message.lower():
            self.accounts_page.clear_qr_image()
        self.accounts_page.set_status(message, error=False)

    def _handle_qr_login_completed(self, payload: dict[str, Any]) -> None:
        profile_name = str(payload.get("profile") or self.accounts_page.current_profile_name())
        self.accounts_page.clear_qr_image()
        self.accounts_page.set_qr_running(False)
        self._reload_profiles()
        self.accounts_page.select_profile(profile_name)
        self.accounts_page.set_status("Dang nhap QR thanh cong. Dang nap du lieu tai khoan...", error=False)
        self._load_account_info_after_qr(profile_name, payload)
        self._log_desktop_event("INFO", str(payload.get("message") or "Dang nhap QR thanh cong."))

    def _handle_qr_login_failed(self, message: str) -> None:
        self.accounts_page.clear_qr_image()
        self.accounts_page.set_qr_running(False)
        if "Cannot get scan result" in message:
            self.accounts_page.set_status("Da quet ma nhung chua xac nhan dang nhap tren dien thoai, hoac QR da het han.", error=True)
        elif "Cannot get confirm result" in message:
            self.accounts_page.set_status("Da quet QR nhung Zalo khong nhan duoc buoc xac nhan tren dien thoai.", error=True)
        else:
            self.accounts_page.set_status(message, error=True)
        self._log_desktop_event("ERROR", f"QR login failed: {message}")

    def _load_account_info_after_qr(self, profile_name: str, login_payload: dict[str, Any]) -> None:
        profile = self._resolve_profile(profile_name)

        def handle_result(result: Any) -> None:
            display: dict[str, Any] = {
                "login": login_payload,
                "account_info": result.result,
            }
            if result.stderr:
                display["stderr"] = result.stderr
            self.accounts_page.show_result(display, error=not bool(result.ok))
            if result.ok:
                self.accounts_page.set_status("Dang nhap QR thanh cong va da nap du lieu tai khoan.", error=False)
            else:
                self.accounts_page.set_status("Dang nhap QR thanh cong nhung khong nap duoc du lieu tai khoan.", error=True)

        def handle_failure(message: str) -> None:
            display = {
                "login": login_payload,
                "account_info_error": message,
            }
            self.accounts_page.show_result(display, error=False)
            self.accounts_page.set_status("Dang nhap QR thanh cong nhung khong nap duoc du lieu tai khoan.", error=True)

        self._run_background(
            "account_fetch_after_qr",
            lambda: self.account_service.execute(
                self.settings.node_executable,
                profile,
                "fetchAccountInfo",
                [],
                timeout_seconds=self.settings.request_timeout_seconds,
            ),
            handle_result,
            handle_failure,
        )

    def _execute_account_call(self, profile_name: str, method: str, args: list[object]) -> None:
        profile = self._resolve_profile(profile_name)
        self.accounts_page.set_status(f"Dang chay {method}...", error=False)

        def handle_result(result: Any) -> None:
            payload = result.result
            if result.stderr.strip():
                self._log_desktop_event("DEBUG", f"{profile.name}: {method} stderr -> {result.stderr}")
            if result.ok and method in ACCOUNT_CACHEABLE_METHODS:
                self._cache_account_payload(profile.name, method, payload)
            display = payload if result.ok else (payload if result.stderr == "" else {"result": payload, "stderr": result.stderr})
            self.accounts_page.show_result(display, error=not bool(result.ok))
            self.accounts_page.set_status(self._build_result_status(method, payload, ok=bool(result.ok)), error=not bool(result.ok))
            self._log_desktop_event("INFO" if result.ok else "WARN", f"{profile.name}: {method}")

        self._run_background(
            f"account_{method}",
            lambda: self.account_service.execute(
                self.settings.node_executable,
                profile,
                method,
                args,
                timeout_seconds=self.settings.request_timeout_seconds,
            ),
            handle_result,
            lambda message: self.accounts_page.set_status(message, error=True),
        )

    def _handle_account_context_action(self, action: str, payload: object) -> None:
        data = payload if isinstance(payload, dict) else {}
        profile_names = self._normalize_profile_names(data.get("profile_names"))
        if action == "load_groups_cached":
            self._show_cached_account_results(profile_names, "getAllGroups", "Danh sach nhom")
            return
        if action == "load_groups_live":
            self._execute_account_profiles_call(profile_names, "getAllGroups", [])
            return
        if action == "load_friends_cached":
            self._show_cached_account_results(profile_names, "getAllFriends", "Danh sach ban be")
            return
        if action == "load_friends_live":
            self._execute_account_profiles_call(profile_names, "getAllFriends", [])
            return

        method_map = {
            "fetch_account_info": "fetchAccountInfo",
            "get_own_id": "getOwnId",
            "get_cookie": "getCookie",
            "get_alias_list": "getAliasList",
        }
        method = method_map.get(action)
        if method is None:
            self.accounts_page.set_status(f"Khong ho tro tac vu: {action}", error=True)
            return
        self._execute_account_profiles_call(profile_names, method, [])

    def _normalize_profile_names(self, value: object) -> list[str]:
        seen: set[str] = set()
        normalized: list[str] = []
        if isinstance(value, str):
            candidates = [value]
        elif isinstance(value, (list, tuple, set)):
            candidates = [str(item).strip() for item in value]
        else:
            candidates = []
        for candidate in candidates:
            name = candidate.strip()
            if not name or name in seen:
                continue
            seen.add(name)
            normalized.append(name)
        if normalized:
            return normalized
        current_name = self.accounts_page.current_profile_name()
        return [current_name] if current_name else []

    def _cache_account_payload(self, profile_name: str, cache_key: str, payload: Any) -> None:
        try:
            self.account_cache_service.save(profile_name, cache_key, payload)
        except Exception as error:
            self._log_desktop_event("DEBUG", f"Cache {cache_key} for {profile_name} failed: {error}")

    def _show_cached_account_results(self, profile_names: list[str], cache_key: str, title: str) -> None:
        targets = self._normalize_profile_names(profile_names)
        cached_payloads: list[dict[str, Any]] = []
        missing_profiles: list[str] = []
        for profile_name in targets:
            cached = self.account_cache_service.load(profile_name, cache_key)
            if cached is None:
                missing_profiles.append(profile_name)
                continue
            cached_payloads.append(cached)

        display = {
            "title": title,
            "cache_key": cache_key,
            "cached_profiles": cached_payloads,
            "missing_profiles": missing_profiles,
        }
        if cached_payloads:
            self.accounts_page.show_result(display, error=False)
            suffix = "" if not missing_profiles else f" | Thieu cache: {', '.join(missing_profiles)}"
            self.accounts_page.set_status(
                f"Da tai du lieu cu {cache_key} cho {len(cached_payloads)}/{len(targets)} profile.{suffix}",
                error=False,
            )
            self._log_desktop_event("INFO", f"Loaded cached {cache_key} for {len(cached_payloads)} profile.")
            return
        self.accounts_page.show_result(display, error=True)
        self.accounts_page.set_status(f"Chua co du lieu cu cho {cache_key}.", error=True)
        self._log_desktop_event("WARN", f"No cached {cache_key} for selected profiles.")

    def _execute_account_profiles_call(self, profile_names: list[str], method: str, args: list[object]) -> None:
        targets = self._normalize_profile_names(profile_names)
        if not targets:
            self.accounts_page.set_status("Khong co profile nao duoc chon.", error=True)
            return
        if len(targets) == 1:
            self._execute_account_call(targets[0], method, args)
            return

        self.accounts_page.set_status(f"Dang chay {method} cho {len(targets)} profile...", error=False)

        def work() -> list[dict[str, Any]]:
            responses: list[dict[str, Any]] = []
            for profile_name in targets:
                profile = self._resolve_profile(profile_name)
                try:
                    result = self.account_service.execute(
                        self.settings.node_executable,
                        profile,
                        method,
                        args,
                        timeout_seconds=self.settings.request_timeout_seconds,
                    )
                    responses.append(
                        {
                            "profile": profile.name,
                            "ok": bool(result.ok),
                            "result": result.result,
                            "stderr": result.stderr,
                        }
                    )
                except Exception as error:
                    responses.append(
                        {
                            "profile": profile.name,
                            "ok": False,
                            "result": None,
                            "stderr": str(error),
                        }
                    )
            return responses

        def handle_result(results: list[dict[str, Any]]) -> None:
            success_count = 0
            for item in results:
                profile_name = str(item.get("profile") or "")
                ok = bool(item.get("ok"))
                payload = item.get("result")
                stderr = str(item.get("stderr") or "").strip()
                if stderr:
                    self._log_desktop_event("DEBUG", f"{profile_name}: {method} stderr -> {stderr}")
                if ok:
                    success_count += 1
                    if method in ACCOUNT_CACHEABLE_METHODS:
                        self._cache_account_payload(profile_name, method, payload)
                self._log_desktop_event("INFO" if ok else "WARN", f"{profile_name}: {method}")
            display = {
                "method": method,
                "profile_results": results,
            }
            has_error = success_count != len(results)
            self.accounts_page.show_result(display, error=has_error)
            self.accounts_page.set_status(
                f"Da chay {method} cho {len(results)} profile. Thanh cong {success_count}/{len(results)}.",
                error=has_error,
            )

        self._run_background(
            f"accounts_{method}_multi",
            work,
            handle_result,
            lambda message: self.accounts_page.set_status(message, error=True),
        )

    def _show_cached_workspace_results(self, profile_name: str, cache_key: str, page: QWidget) -> None:
        profile = self._resolve_profile(profile_name)
        status_setter = getattr(page, "set_status")
        result_setter = getattr(page, "show_result")
        cached = self.account_cache_service.load(profile.name, cache_key)
        if cached is None:
            result_setter([], error=True)
            status_setter(f"Chưa có dữ liệu cũ cho {cache_key}. Hãy chọn Quét dữ liệu mới trước.", error=True)
            self._log_desktop_event("WARN", f"No cached {cache_key} for {profile.name}.")
            return
        result_setter(cached, error=False)
        status_setter(f"Đã tải dữ liệu cũ {cache_key} cho {profile.name}.", error=False)
        self._log_desktop_event("INFO", f"Loaded cached {cache_key} for {profile.name}.")

    def _execute_bridge_call(self, profile_name: str, method: str, args: list[object], page: QWidget) -> None:
        profile = self._resolve_profile(profile_name)
        bridge_profile = self.account_service.build_bridge_profile(profile)
        status_setter = getattr(page, "set_status")
        result_setter = getattr(page, "show_result")
        status_setter(f"Dang chay {method}...", error=False)

        def handle_result(result: Any) -> None:
            payload = result.result
            if result.stderr.strip():
                self._log_desktop_event("DEBUG", f"{profile.name}: {method} stderr -> {result.stderr}")
            if result.ok and method in ACCOUNT_CACHEABLE_METHODS:
                self._cache_account_payload(profile.name, method, payload)
            display = payload if result.ok else (payload if result.stderr == "" else {"result": payload, "stderr": result.stderr})
            result_setter(display, error=not bool(result.ok))
            if hasattr(page, "catalog"):
                page.catalog.set_result(display, error=not bool(result.ok))
            status_setter(self._build_result_status(method, payload, ok=bool(result.ok)), error=not bool(result.ok))
            self._log_desktop_event("INFO" if result.ok else "WARN", f"{profile.name}: {method}")

        self._run_background(
            f"zca_{method}",
            lambda: self.zca_bridge_service.execute(
                self.settings.node_executable,
                method,
                args=args,
                profile=bridge_profile,
                timeout_seconds=self.settings.request_timeout_seconds,
            ),
            handle_result,
            lambda message: status_setter(message, error=True),
        )

    def _start_event_monitor(self, profile_name: str, listeners: list[str]) -> None:
        profile = self._resolve_profile(profile_name)
        self.events_page.set_status(f"Dang bat listener: {', '.join(listeners)}", error=False)
        try:
            self.event_monitor_service.start(
                self.settings.node_executable,
                self.project_dir,
                listeners,
                profile=asdict(self.account_service.build_bridge_profile(profile)),
            )
        except Exception as error:
            self.events_page.set_status(str(error), error=True)

    def _stop_event_monitor(self) -> None:
        self.event_monitor_service.stop()

    def _handle_event_monitor_payload(self, payload: dict[str, Any]) -> None:
        self.events_page.add_event(payload)
        listener = str(payload.get("listener") or "-")
        self._log_desktop_event("DEBUG", f"Listener event: {listener}")

    def _handle_event_monitor_status(self, status: str) -> None:
        running = status == "running"
        self.events_page.set_listener_running(running)
        if status == "running":
            self.events_page.set_status("Listener dang chay.", error=False)
        elif status == "starting":
            self.events_page.set_status("Dang khoi tao listener...", error=False)
        else:
            self.events_page.set_status("Listener da dung.", error=False)

    def _run_bulk_jobs(self, profile_name: str, jobs_text: str, delay_seconds: float) -> None:
        try:
            jobs_payload = self._parse_json_text(jobs_text, [])
            if not isinstance(jobs_payload, list):
                raise ValueError("Bulk jobs JSON phai la array.")
            jobs = [
                BulkJob(
                    label=str(item.get("label") or item.get("method") or f"Job {index + 1}"),
                    method=str(item.get("method") or ""),
                    args=list(item.get("args") or []),
                    retry_count=int(item.get("retry_count", 1)),
                )
                for index, item in enumerate(jobs_payload)
                if isinstance(item, dict) and item.get("method")
            ]
            if not jobs:
                raise ValueError("Khong co job hop le trong bulk queue.")
        except Exception as error:
            self.advanced_page.set_status(str(error), error=True)
            return

        assessment = self._prepare_batch_operation(
            category="advanced",
            operation="bulk_queue",
            profile_name=profile_name,
            item_count=len(jobs),
            payload={
                "jobs": [
                    {"label": job.label, "method": job.method, "retry_count": job.retry_count}
                    for job in jobs
                ],
                "delay_seconds": delay_seconds,
            },
            summary=f"Bulk queue se xu ly {len(jobs)} job cho profile {profile_name}.",
        )
        if assessment is None:
            self.advanced_page.set_status("Bulk queue da bi huy hoac vuot nguong an toan.", error=True)
            return
        if self.settings.dry_run:
            message = f"Dry-run: se chay {len(jobs)} bulk job cho profile {profile_name}."
            self.advanced_page.show_bulk_result(message, error=False)
            self._record_audit_event(
                category="advanced",
                operation="bulk_queue",
                profile_name=profile_name,
                item_count=len(jobs),
                status="dry_run",
                summary=message,
                payload={"jobs": [job.method for job in jobs], "delay_seconds": delay_seconds},
                warnings=assessment.warnings,
                dry_run=True,
            )
            return

        profile = self._resolve_profile(profile_name)
        bridge_profile = self.account_service.build_bridge_profile(profile)
        self._bulk_cancel_requested = False
        self.advanced_page.set_bulk_running(True)
        self.advanced_page.update_bulk_progress({"percent": 0, "detail": f"Dang chuan bi {len(jobs)} bulk jobs..."})
        self.advanced_page.set_status(f"Dang chay {len(jobs)} bulk jobs...", error=False)

        def executor(method: str, args: list[object]) -> Any:
            return self.zca_bridge_service.execute(
                self.settings.node_executable,
                method,
                args=args,
                profile=bridge_profile,
                timeout_seconds=self.settings.request_timeout_seconds,
            )

        self._run_background(
            "zca_bulk_queue",
            lambda report: self.bulk_job_service.run_jobs(
                jobs,
                executor,
                delay_seconds,
                progress_callback=lambda progress: report(
                    {
                        "current": progress.current,
                        "total": progress.total,
                        "label": progress.label,
                        "method": progress.method,
                        "phase": progress.phase,
                        "percent": progress.percent,
                        "detail": progress.detail,
                    }
                ),
                should_cancel=lambda: self._bulk_cancel_requested,
            ),
            lambda result: self._handle_bulk_job_result(profile_name, jobs, delay_seconds, assessment, result),
            lambda message: self._handle_bulk_job_failure(profile_name, jobs, delay_seconds, assessment, message),
            on_progress=self.advanced_page.update_bulk_progress,
            supports_progress=True,
        )

    def _cancel_bulk_jobs(self) -> None:
        self._bulk_cancel_requested = True
        self.advanced_page.set_status("Da gui yeu cau huy bulk queue. He thong se dung o moc an toan tiep theo.", error=False)

    def _handle_bulk_job_result(
        self,
        profile_name: str,
        jobs: list[BulkJob],
        delay_seconds: float,
        assessment: BatchAssessment,
        result: list[dict[str, Any]],
    ) -> None:
        self.advanced_page.show_bulk_result(result, error=False)
        ok_count = sum(1 for item in result if item.get("ok"))
        status = "cancelled" if self._bulk_cancel_requested else "success"
        summary = (
            f"Bulk queue hoan tat: {ok_count}/{len(result)} job thanh cong."
            if not self._bulk_cancel_requested
            else f"Bulk queue da dung som: {ok_count}/{len(result)} job thanh cong truoc khi huy."
        )
        self.advanced_page.set_status(summary, error=False)
        self._record_audit_event(
            category="advanced",
            operation="bulk_queue",
            profile_name=profile_name,
            item_count=len(jobs),
            status=status,
            summary=summary,
            payload={
                "jobs": [job.method for job in jobs],
                "delay_seconds": delay_seconds,
                "ok_count": ok_count,
                "result_count": len(result),
            },
            warnings=assessment.warnings,
            dry_run=False,
        )

    def _handle_bulk_job_failure(
        self,
        profile_name: str,
        jobs: list[BulkJob],
        delay_seconds: float,
        assessment: BatchAssessment,
        message: str,
    ) -> None:
        self.advanced_page.show_bulk_result(message, error=True)
        self._record_audit_event(
            category="advanced",
            operation="bulk_queue",
            profile_name=profile_name,
            item_count=len(jobs),
            status="error",
            summary=message,
            payload={"jobs": [job.method for job in jobs], "delay_seconds": delay_seconds},
            warnings=assessment.warnings,
            dry_run=False,
        )

    def _reload_settings(self) -> None:
        self.settings = self.settings_service.load()
        self._apply_settings()
        self._reload_profiles()
        self._reload_config()
        self._refresh_data()
        self._refresh_group_tools()
        self._reload_integrations()
        self.settings_page.set_message("Da tai lai settings.", error=False)

    def _detect_settings(self) -> None:
        entry_files = discover_entry_files(Path(self.settings_page.project_dir_input.text().strip() or self.project_dir))
        detected_node = detect_node_executable()
        node_runtime = inspect_node_runtime(detected_node)
        self.settings_page.node_input.setText(detected_node)
        self.settings_page.entry_combo.clear()
        self.settings_page.entry_combo.addItems(entry_files or ["index.js"])
        message = "Da detect lai Node va entry file."
        if node_runtime.error:
            message += f" {node_runtime.error}"
        elif node_runtime.version_text:
            message += f" Dang dung {node_runtime.version_text}."
            if not node_runtime.is_supported(20):
                message += " Bot chinh yeu cau Node.js 20+."
        self.settings_page.set_message(message, error=bool(node_runtime.error or not node_runtime.is_supported(20)))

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
        self._reload_profiles()
        self._reload_config()
        self._refresh_data()
        self._refresh_group_tools()
        self._refresh_integration_capabilities()
        message = "Da luu settings."
        if self.node_runtime_info.error:
            message += f" {self.node_runtime_info.error}"
        elif self.node_runtime_info.version_text:
            message += f" Dang dung {self.node_runtime_info.version_text}."
            if not self.node_runtime_info.is_supported(20):
                message += " Bot chinh yeu cau Node.js 20+."
        self.settings_page.set_message(message, error=bool(self.node_runtime_info.error or not self.node_runtime_info.is_supported(20)))

    def _reload_integrations(self) -> None:
        self.integration_settings = self.integration_service.load()
        if self.webhook_adapter.is_running():
            self.webhook_adapter.config = dict(self.integration_settings.webhook)
        else:
            self.webhook_adapter = self.integration_service.build_webhook_adapter(self.integration_settings)
            self.webhook_runtime_url = self.webhook_adapter.webhook_url()
        self.integration_page.load_settings(self.integration_settings)
        runtime_url = self.webhook_runtime_url if self.webhook_adapter.is_running() else self.webhook_adapter.webhook_url()
        self.integration_page.set_webhook_runtime_status(self.webhook_adapter.is_running(), runtime_url)
        self._refresh_integration_capabilities()

    def _save_integrations(self) -> None:
        self.integration_settings = self.integration_page.collect_settings()
        self.integration_service.save(self.integration_settings)
        if self.webhook_adapter.is_running():
            self.webhook_adapter.config = dict(self.integration_settings.webhook)
        else:
            self.webhook_adapter = self.integration_service.build_webhook_adapter(self.integration_settings)
            self.webhook_runtime_url = self.webhook_adapter.webhook_url()
        self._refresh_integration_capabilities()
        runtime_url = self.webhook_runtime_url if self.webhook_adapter.is_running() else self.webhook_adapter.webhook_url()
        self.integration_page.set_webhook_runtime_status(self.webhook_adapter.is_running(), runtime_url)
        self.integration_page.set_center_message("Da luu cau hinh integration.", error=False)
        self._show_status_message("Da luu integration settings.")

    def _refresh_integration_capabilities(self) -> None:
        rows = self.integration_service.capability_rows(self.integration_settings, self.project_dir)
        self.integration_page.set_capability_rows(rows)

    def _collect_current_integration_settings(self, persist: bool = False) -> IntegrationSettings:
        self.integration_settings = self.integration_page.collect_settings()
        if persist:
            self.integration_service.save(self.integration_settings)
        if self.webhook_adapter.is_running():
            self.webhook_adapter.config = dict(self.integration_settings.webhook)
        else:
            self.webhook_adapter = self.integration_service.build_webhook_adapter(self.integration_settings)
            self.webhook_runtime_url = self.webhook_adapter.webhook_url()
        self._refresh_integration_capabilities()
        return self.integration_settings

    def _run_background(
        self,
        task_id: str,
        work: Callable[[], Any] | Callable[[Callable[[object], None]], Any],
        on_success: Callable[[Any], None],
        on_failure: Callable[[str], None] | None = None,
        on_progress: Callable[[Any], None] | None = None,
        supports_progress: bool = False,
    ) -> None:
        task = FunctionTask(task_id, work, supports_progress=supports_progress)
        task.signals.succeeded.connect(lambda _task_name, result: on_success(result))
        if on_progress is not None:
            task.signals.progress.connect(lambda _task_name, payload: on_progress(payload))
        task.signals.failed.connect(
            lambda _task_name, message, traceback_text: self._handle_background_failure(
                task_id, message, traceback_text, on_failure
            )
        )
        self.thread_pool.start(task)

    def _handle_background_failure(
        self,
        task_id: str,
        message: str,
        traceback_text: str,
        on_failure: Callable[[str], None] | None,
    ) -> None:
        self._log_desktop_event("ERROR", f"{task_id}: {message}")
        self._log_desktop_event("DEBUG", traceback_text)
        if on_failure:
            on_failure(message)
            return
        self._show_status_message(message, translate=False)
        self.integration_page.set_center_message(message, error=True)
        self.integration_page.set_explorer_message(message, error=True)
        self.integration_page.set_zns_message(message, error=True)
        self.integration_page.set_webhook_message(message, error=True)

    def _test_official_connection(self) -> None:
        settings = self._collect_current_integration_settings()
        adapter = self.integration_service.build_official_oa_adapter(settings)
        self.integration_page.set_official_status("Dang kiem tra ket noi OA...", ok=True)
        self._run_background(
            "official_oa_test",
            adapter.test_connection,
            self._handle_official_test_result,
            lambda message: self.integration_page.set_official_status(message, ok=False),
        )

    def _handle_official_test_result(self, response: AdapterResponse) -> None:
        meta = f"{response.request_method} {response.request_url or '-'} | {response.status_code or '-'}"
        detail = meta if response.ok else f"{meta} | {response.error or 'Request that bai'}"
        self.integration_page.set_official_status(detail, ok=response.ok)
        self.integration_page.set_center_message("Da kiem tra ket noi Official OA.", error=not response.ok)
        self._log_desktop_event("INFO" if response.ok else "ERROR", f"Official OA test: {detail}")

    def _refresh_official_token(self) -> None:
        settings = self._collect_current_integration_settings()
        adapter = self.integration_service.build_official_oa_adapter(settings)
        self.integration_page.set_center_message("Dang refresh access token...", error=False)

        def handle_result(response: AdapterResponse) -> None:
            tokens = self._extract_tokens_from_response(response)
            if response.ok and tokens:
                self.integration_settings.official_oa.update(tokens)
                self.integration_service.save(self.integration_settings)
                self.integration_page.load_settings(self.integration_settings)
            detail = response.error or "Da refresh token."
            self.integration_page.set_center_message(detail if not response.ok else "Da refresh token.", error=not response.ok)
            self._log_desktop_event("INFO" if response.ok else "ERROR", f"Refresh token: {response.request_url} {detail}")
            self._refresh_integration_capabilities()

        self._run_background(
            "official_oa_refresh_token",
            adapter.refresh_access_token,
            handle_result,
            lambda message: self.integration_page.set_center_message(message, error=True),
        )

    def _test_community_connection(self) -> None:
        settings = self._collect_current_integration_settings()
        adapter = self.integration_service.build_community_adapter(settings, self.project_dir)
        self.integration_page.set_community_status("Dang kiem tra session unofficial...", ok=True)
        self._run_background(
            "community_session_test",
            adapter.test_connection,
            lambda response: self._handle_community_test_result(response),
            lambda message: self.integration_page.set_community_status(message, ok=False),
        )

    def _handle_community_test_result(self, response: AdapterResponse) -> None:
        detail = response.response_text or response.error or "Khong co thong tin phan hoi."
        self.integration_page.set_community_status(detail, ok=response.ok)
        self.integration_page.set_center_message("Da kiem tra community adapter.", error=not response.ok)
        self._log_desktop_event("INFO" if response.ok else "ERROR", f"Community adapter test: {detail}")

    def _run_api_explorer(self) -> None:
        try:
            settings = self._collect_current_integration_settings()
            context = self.integration_page.explorer_request_context()
            payload = self._parse_json_text(context["payload_text"], {})
            if not isinstance(payload, dict):
                raise ValueError("Payload JSON cho API Explorer phai la object.")
            adapter = self.integration_service.build_adapter(context["adapter_id"], settings, self.project_dir)
        except Exception as error:
            self.integration_page.set_explorer_message(str(error), error=True)
            return

        self.integration_page.set_explorer_message("Dang gui request...", error=False)

        def handle_result(response: AdapterResponse) -> None:
            meta = f"{response.request_method} {response.request_url or '-'} | {response.status_code or '-'}"
            display_text = response.response_text or response.error or "(empty response)"
            self.integration_page.show_explorer_response(display_text, response.ok, meta if response.ok else f"{meta} | {response.error}")
            self._record_explorer_history(context, response)
            self._log_desktop_event("INFO" if response.ok else "ERROR", f"API Explorer {context['action']}: {meta}")

        self._run_background(
            "api_explorer",
            lambda: self._perform_explorer_action(adapter, context, payload),
            handle_result,
            lambda message: self.integration_page.set_explorer_message(message, error=True),
        )

    def _perform_explorer_action(
        self,
        adapter: BaseAdapter,
        context: dict[str, str],
        payload: dict[str, Any],
    ) -> AdapterResponse:
        action = context["action"]
        if action == "test_connection":
            return adapter.test_connection()
        if action == "send_text":
            return adapter.send_text(**payload)
        if action == "get_recent_messages":
            return adapter.get_recent_messages(**payload)
        if action == "upload_file":
            file_path = Path(str(payload.get("file_path") or "")).expanduser()
            return adapter.upload_file(file_path)
        if action == "list_groups":
            return adapter.list_groups(**payload)
        if action == "refresh_access_token":
            refresh_method = getattr(adapter, "refresh_access_token", None)
            if callable(refresh_method):
                return refresh_method()
            return AdapterResponse(False, None, "", "POST", "", "Adapter khong ho tro refresh_access_token().")
        if action == "custom_request":
            return self._perform_custom_request(adapter, context, payload)
        return AdapterResponse(False, None, "", "GET", "", f"Action khong duoc ho tro: {action}")

    def _perform_custom_request(
        self,
        adapter: BaseAdapter,
        context: dict[str, str],
        payload: dict[str, Any],
    ) -> AdapterResponse:
        method = str(payload.get("method") or context["method"] or "GET").upper()
        url = str(payload.get("url") or context["endpoint"] or "").strip()
        if not url:
            raise ValueError("Custom request bat buoc co url.")

        headers_payload = payload.get("headers") or {}
        params_payload = payload.get("params") or {}
        data_payload = payload.get("data") or None
        json_body = payload.get("json_body") if "json_body" in payload else None

        if not isinstance(headers_payload, dict):
            raise ValueError("headers phai la object JSON.")
        if not isinstance(params_payload, dict):
            raise ValueError("params phai la object JSON.")
        if data_payload is not None and not isinstance(data_payload, dict):
            raise ValueError("data phai la object JSON neu co su dung.")

        headers = {**adapter.default_headers(), **{str(key): str(value) for key, value in headers_payload.items()}}
        file_path_text = str(payload.get("file_path") or "").strip()
        if file_path_text:
            file_path = Path(file_path_text).expanduser()
            if not file_path.exists():
                return AdapterResponse(False, None, url, method, "", f"Khong tim thay file: {file_path}")
            with file_path.open("rb") as handle:
                return adapter.request(
                    method,
                    url,
                    headers=headers,
                    params=params_payload,
                    json_body=json_body if isinstance(json_body, dict) else None,
                    data=data_payload,
                    files={"file": (file_path.name, handle, "application/octet-stream")},
                )

        return adapter.request(
            method,
            url,
            headers=headers,
            params=params_payload,
            json_body=json_body if isinstance(json_body, dict) else None,
            data=data_payload,
        )

    def _record_explorer_history(self, context: dict[str, str], response: AdapterResponse) -> None:
        adapter_rows = {row["adapter_id"]: row["adapter"] for row in self.integration_service.capability_rows(self.integration_settings, self.project_dir)}
        item = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "adapter": adapter_rows.get(context["adapter_id"], context["adapter_id"]),
            "adapter_id": context["adapter_id"],
            "action": context["action"],
            "action_id": context["action"],
            "ok": response.ok,
            "status_code": response.status_code,
            "request_url": response.request_url,
            "payload": context["payload_text"][:4000],
            "response_text": (response.response_text or response.error or "")[:12000],
        }
        self.integration_page.add_history_entry(item)
        self.integration_settings = self.integration_page.collect_settings()
        self.integration_service.save(self.integration_settings)

    def _send_zns_template(self) -> None:
        try:
            settings = self._collect_current_integration_settings()
            context = self.integration_page.zns_request_context()
            template_data = self._parse_json_text(context["payload_text"], {})
            if not isinstance(template_data, dict):
                raise ValueError("Template Data JSON phai la object.")
            if not context["template_id"]:
                raise ValueError("Template ID khong duoc de trong.")
            if not context["phone"]:
                raise ValueError("Phone / UID khong duoc de trong.")
            adapter = self.integration_service.build_zns_adapter(settings)
        except Exception as error:
            self.integration_page.set_zns_message(str(error), error=True)
            return

        def handle_result(response: AdapterResponse) -> None:
            meta = f"{response.request_method} {response.request_url or '-'} | {response.status_code or '-'}"
            display_text = response.response_text or response.error or "(empty response)"
            self.integration_page.show_zns_response(display_text, response.ok, meta if response.ok else f"{meta} | {response.error}")
            self._record_explorer_history(
                {
                    "adapter_id": "zns",
                    "action": "send_text",
                    "payload_text": json.dumps(
                        {
                            "phone": context["phone"],
                            "template_id": context["template_id"],
                            "tracking_id": context["tracking_id"],
                            "template_data": template_data,
                            "development_mode": context["development_mode"] == "true",
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                },
                response,
            )
            self._log_desktop_event("INFO" if response.ok else "ERROR", f"ZNS send: {meta}")

        self.integration_page.set_zns_message("Dang gui test ZNS...", error=False)
        self._run_background(
            "zns_send",
            lambda: adapter.send_text(
                phone=context["phone"],
                template_id=context["template_id"],
                tracking_id=context["tracking_id"],
                template_data=template_data,
                development_mode=context["development_mode"] == "true",
            ),
            handle_result,
            lambda message: self.integration_page.set_zns_message(message, error=True),
        )

    def _start_webhook_listener(self) -> None:
        self._collect_current_integration_settings(persist=True)
        if self.webhook_adapter.is_running():
            self.integration_page.set_webhook_message("Webhook listener dang chay. Neu doi config, hay stop roi start lai.", error=False)
            return
        self.webhook_adapter = self.integration_service.build_webhook_adapter(self.integration_settings)
        try:
            self.webhook_adapter.start_server(self.webhook_event_received.emit)
        except OSError as error:
            self.integration_page.set_webhook_message(f"Khong mo duoc webhook listener: {error}", error=True)
            self._log_desktop_event("ERROR", f"Webhook start failed: {error}")
            return
        self.webhook_runtime_url = self.webhook_adapter.webhook_url()
        self.integration_page.set_webhook_runtime_status(True, self.webhook_runtime_url)
        self.integration_page.set_webhook_message("Webhook listener da bat.", error=False)
        self._log_desktop_event("INFO", f"Webhook listener started: {self.webhook_runtime_url}")

    def _stop_webhook_listener(self) -> None:
        if self.webhook_adapter.is_running():
            self.webhook_adapter.stop_server()
            self._log_desktop_event("WARN", "Webhook listener stopped.")
        url = self.webhook_adapter.webhook_url()
        self.webhook_runtime_url = url
        self.integration_page.set_webhook_runtime_status(False, url)
        self.integration_page.set_webhook_message("Webhook listener da dung.", error=False)

    def _handle_webhook_event(self, event: WebhookEvent) -> None:
        self.integration_page.add_webhook_event(event)
        level = "INFO" if event.signature_valid else "WARN"
        self._log_desktop_event(level, f"Webhook event {event.event_type} | signature={'PASS' if event.signature_valid else 'FAIL'}")

    def _extract_tokens_from_response(self, response: AdapterResponse) -> dict[str, str]:
        if not response.response_text.strip():
            return {}
        try:
            payload = json.loads(response.response_text)
        except json.JSONDecodeError:
            return {}

        token_payload = payload if isinstance(payload, dict) else {}
        nested = token_payload.get("data")
        if isinstance(nested, dict):
            token_payload = {**nested, **token_payload}

        result: dict[str, str] = {}
        access_token = token_payload.get("access_token")
        refresh_token = token_payload.get("refresh_token")
        if access_token:
            result["access_token"] = str(access_token)
        if refresh_token:
            result["refresh_token"] = str(refresh_token)
        return result

    def _parse_json_text(self, text: str, default: Any) -> Any:
        stripped = text.strip()
        if not stripped:
            return default
        try:
            return json.loads(stripped)
        except json.JSONDecodeError as error:
            raise ValueError(f"JSON loi dong {error.lineno}, cot {error.colno}: {error.msg}") from error

    def _build_result_status(self, method: str, payload: Any, *, ok: bool) -> str:
        if not ok:
            return f"Lenh {method} that bai."
        if payload is None:
            return f"Da chay {method}. Khong co du lieu tra ve."
        if isinstance(payload, str):
            return f"Da chay {method}. {'Khong co du lieu tra ve.' if not payload.strip() else 'Da nhan ket qua.'}"
        if isinstance(payload, (list, tuple, set)):
            return f"Da chay {method}. Nhan {len(payload)} muc du lieu."
        if isinstance(payload, dict):
            return f"Da chay {method}. Nhan {len(payload)} truong du lieu."
        return f"Da chay {method}. Hoan tat."

    def _log_desktop_event(self, level_name: str, message: str) -> None:
        message = strip_ansi_sequences(message).strip()
        level = LogLevel[level_name]
        self.python_logger.log(getattr(logging, level_name, logging.INFO), message)
        entry = LogEntry(
            timestamp=datetime.now().strftime("%H:%M:%S"),
            stream="DESKTOP",
            level=level,
            message=message,
        )
        self._handle_log_entry(entry)
        self._show_status_message(message, translate=False)

    def _show_status_message(self, message: str, timeout_ms: int = 6000, *, translate: bool = True) -> None:
        raw = strip_ansi_sequences(str(message or ""))
        text = (vi(raw) if translate else raw).replace("\n", " ").strip()
        if len(text) > 140:
            text = text[:137].rstrip() + "..."
        self.statusBar().showMessage(text, timeout_ms)

    def _kill_process(self) -> None:
        answer = QMessageBox.question(
            self,
            vi("Kill process"),
            vi("Ban chac chan muon kill process ngay lap tuc?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.process_manager.kill()

    def _handle_process_snapshot(self, snapshot: ProcessSnapshot) -> None:
        warnings = self._build_dashboard_warnings()
        self.dashboard_page.update_snapshot(snapshot, warnings)
        self.status_chip.setText(vi(snapshot.status))
        self._set_status_chip_color(snapshot.status)
        node_supported = self.node_runtime_info.is_supported(20)
        self.dashboard_page.start_button.setEnabled((not snapshot.is_running) and node_supported)
        self.dashboard_page.restart_button.setEnabled(snapshot.is_running or node_supported)
        self.top_start_button.setEnabled((not snapshot.is_running) and node_supported)
        self.top_stop_button.setEnabled(snapshot.is_running)
        self.top_restart_button.setEnabled(snapshot.is_running or node_supported)
        self.project_label.setText(vi(f"Project: {snapshot.project_dir} | Entry file: {snapshot.entry_file}"))

    def _refresh_dashboard_snapshot(self) -> None:
        self._handle_process_snapshot(self.process_manager.snapshot())

    def _handle_log_entry(self, entry: LogEntry) -> None:
        self.log_page.add_entry(entry)

    def _build_dashboard_warnings(self) -> list[str]:
        warnings: list[str] = []
        if self.settings.dry_run:
            warnings.append("Dry-run dang bat: tac vu hang loat chi audit, khong thuc thi.")
        warnings.append(
            f"Worker pool: {self.thread_pool.maxThreadCount()} | Timeout: {self.settings.request_timeout_seconds}s | "
            f"Quota/phien: {self.settings.session_operation_limit}"
        )
        scenario = self.settings.seeding_group_test
        if scenario.enabled:
            warnings.append(
                "Kich ban mau seeding nhom test dang bat: "
                f"detect={scenario.detect_group_links}, "
                f"join={scenario.join_detected_groups}, "
                f"welcome={scenario.send_welcome_message}, "
                f"log={scenario.log_join_activity}, "
                f"limit={scenario.session_link_limit}/phien."
            )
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
        elif self.node_runtime_info.error:
            warnings.append(self.node_runtime_info.error)
        elif not self.node_runtime_info.is_supported(20):
            warnings.append(f"Node.js {self.node_runtime_info.version_text or '-'} qua cu. Bot chinh yeu cau Node.js 20+.")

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
        QMainWindow, QWidget { background:#f4f4f4; color:#111; font-family:'Segoe UI'; font-size:12px; }
        #windowTitle { font-size:18px; font-weight:700; color:#202020; padding:0 2px; }
        #infoLine { background:#fafafa; border:1px solid #dadada; padding:4px 6px; color:#303030; }
        #topBar { background:#f7f7f7; border:1px solid #d0d0d0; }
        #navTree { background:#ffffff; border:1px solid #cfcfcf; padding:4px; }
        #navTree::item { padding:8px 10px; margin:1px 0; }
        #navTree::item:selected { background:#d9ecff; color:#2563eb; font-weight:600; }
        #workspaceStack { background:#ffffff; border:1px solid #cfcfcf; }
        #classicToolbar { background:#f7f7f7; border:1px solid #cccccc; }
        #classicSectionTitle { font-weight:600; color:#3a3a3a; }
        #classicSectionLabel { font-weight:600; color:#3a3a3a; }
        #classicSummary, #classicStatus { color:#2f2f2f; padding:2px 0; }
        QGroupBox { border:1px solid #cfcfcf; margin-top:10px; padding:8px; font-weight:600; background:#fff; }
        QGroupBox::title { subcontrol-origin: margin; left:8px; padding:0 4px; }
        QTabWidget::pane { border:1px solid #cfcfcf; background:#fff; }
        QTabBar::tab { background:#f4f4f4; border:1px solid #cfcfcf; padding:6px 12px; margin-right:2px; }
        QTabBar::tab:selected { background:#fff; }
        QHeaderView::section { background:#f9f9f9; border:1px solid #d6d6d6; padding:4px 6px; font-weight:600; }
        QPushButton { background:#f6f6f6; color:#111; border:1px solid #bdbdbd; padding:5px 12px; }
        QPushButton:hover { background:#ededed; }
        QPushButton:disabled { background:#ebebeb; color:#8d8d8d; }
        #runActionButton { background:#33c3a7; color:#fff; border:1px solid #2fa792; border-radius:14px; min-width:54px; }
        QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QSpinBox, QComboBox { background:#fff; border:1px solid #c8c8c8; padding:4px 6px; }
        QTableWidget { background:#fff; border:1px solid #bdbdbd; gridline-color:#cfcfcf; }
        #classicPrimaryTable QHeaderView::section { background:#ffffff; border:1px solid #b9b9b9; padding:3px 6px; }
        #classicPrimaryTable::item:selected { background:#0078d7; color:#fff; }
        #classicSecondaryTable QHeaderView::section { background:#ffffff; border:1px solid #b9b9b9; padding:3px 6px; }
        #classicSecondaryTable::item:selected { background:#0078d7; color:#fff; }
        #logViewer, #stderrViewer { background:#0f172a; color:#f8fafc; border:1px solid #334155; }
        #warningBox { background:#fff7ed; border:1px solid #fdba74; color:#9a3412; }
        #validationLabel { font-weight:600; }
        """

    def _dark_stylesheet(self) -> str:
        return """
        QMainWindow, QWidget { background:#1e1e1e; color:#e5e7eb; font-family:'Segoe UI'; font-size:12px; }
        #windowTitle { font-size:26px; font-weight:700; color:#f8fafc; }
        #topBar { background:#252526; border:1px solid #3f3f46; }
        #navTree { background:#252526; border:1px solid #3f3f46; padding:4px; }
        #navTree::item { padding:8px 12px; margin:1px 0px; }
        #navTree::item:selected { background:#0f766e; color:white; font-weight:600; }
        #workspaceStack { border:1px solid #3f3f46; background:#1f1f1f; }
        #statusCard { background:#111827; border:1px solid #334155; border-radius:18px; }
        #statusCardTitle { color:#94a3b8; font-size:12px; }
        #statusCardValue { font-size:24px; font-weight:700; color:#f8fafc; }
        #statusCardNote, #infoLine { color:#cbd5e1; }
        QGroupBox { border:1px solid #334155; border-radius:16px; margin-top:10px; padding:12px; font-weight:600; }
        QGroupBox::title { subcontrol-origin: margin; left:12px; padding:0 6px; }
        QTabWidget::pane { border:1px solid #334155; border-radius:16px; background:#111827; }
        QTabBar::tab { background:#1f2937; border:1px solid #334155; border-bottom:none; padding:10px 16px; border-top-left-radius:12px; border-top-right-radius:12px; margin-right:4px; }
        QTabBar::tab:selected { background:#0f766e; color:white; }
        QHeaderView::section { background:#1e293b; border:none; padding:8px; font-weight:600; }
        QPushButton { background:#0f766e; color:white; border:none; border-radius:12px; padding:10px 16px; font-weight:600; }
        QPushButton:hover { background:#14b8a6; }
        QPushButton:disabled { background:#334155; color:#94a3b8; }
        QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QSpinBox, QTableWidget, QComboBox { background:#111827; border:1px solid #334155; padding:8px; color:#e5e7eb; }
        #logViewer, #stderrViewer { background:#020617; color:#f8fafc; border:1px solid #334155; border-radius:14px; }
        #warningBox { background:#3f1d0f; border:1px solid #fb923c; border-radius:14px; color:#fdba74; }
        #validationLabel { font-weight:600; }
        """

    def closeEvent(self, event: QCloseEvent) -> None:  # type: ignore[override]
        self._stop_event_monitor()
        self._stop_qr_login()
        if not self.process_manager.is_running():
            self._stop_webhook_listener()
            event.accept()
            return
        answer = QMessageBox.question(
            self,
            vi("Thoat ung dung"),
            vi("Bot dang chay. Ban muon dung bot va thoat khong?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.process_manager.stop()
            self._stop_webhook_listener()
            event.accept()
            return
        event.ignore()
