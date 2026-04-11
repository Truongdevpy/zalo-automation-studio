from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.integration_service import IntegrationSettings
from core.integrations.webhook_adapter import WebhookEvent
from core.localization import vi


class IntegrationPage(QWidget):
    ACTION_OPTIONS: dict[str, list[tuple[str, str]]] = {
        "official_oa": [
            ("test_connection", "Kiem tra OA"),
            ("send_text", "Gui text"),
            ("get_recent_messages", "Lay recent messages"),
            ("upload_file", "Upload file"),
            ("list_groups", "List groups"),
            ("refresh_access_token", "Refresh access token"),
            ("custom_request", "Custom request"),
        ],
        "zns": [
            ("test_connection", "Kiem tra ZNS"),
            ("send_text", "Gui template"),
            ("custom_request", "Custom request"),
        ],
        "community_zca": [("test_connection", "Kiem tra session")],
        "webhook": [("test_connection", "Kiem tra listener")],
    }

    ACTION_HINTS: dict[tuple[str, str], str] = {
        ("official_oa", "test_connection"): "Khong can payload. Adapter se goi endpoint thong tin OA.",
        ("official_oa", "send_text"): '{\n  "user_id": "123456789",\n  "message": "Xin chao tu desktop manager"\n}',
        ("official_oa", "get_recent_messages"): '{\n  "offset": 0,\n  "count": 20\n}',
        ("official_oa", "upload_file"): '{\n  "file_path": "C:/duong_dan/file.pdf"\n}',
        ("official_oa", "list_groups"): "{}",
        ("official_oa", "refresh_access_token"): "{}",
        (
            "official_oa",
            "custom_request",
        ): '{\n  "method": "GET",\n  "url": "https://openapi.zalo.me/v3.0/oa/getoa",\n  "headers": {},\n  "params": {},\n  "json_body": {},\n  "data": {},\n  "file_path": ""\n}',
        ("zns", "test_connection"): "Khong co health-check read-only an toan. Adapter se tra huong dan gui development request.",
        (
            "zns",
            "send_text",
        ): '{\n  "phone": "84901234567",\n  "template_id": "YOUR_TEMPLATE_ID",\n  "tracking_id": "desktop-test-001",\n  "template_data": {\n    "customer_name": "Demo"\n  },\n  "development_mode": true\n}',
        (
            "zns",
            "custom_request",
        ): '{\n  "method": "POST",\n  "url": "https://business.openapi.zalo.me/message/template",\n  "headers": {},\n  "params": {},\n  "json_body": {\n    "phone": "84901234567",\n    "template_id": "YOUR_TEMPLATE_ID",\n    "template_data": {}\n  },\n  "data": {},\n  "file_path": ""\n}',
        ("community_zca", "test_connection"): "Khong can payload. Adapter chi kiem tra session file unofficial trong project.",
        ("webhook", "test_connection"): "Khong can payload. Adapter chi bao listener dang chay hay da dung.",
    }

    ACTION_ENDPOINTS: dict[tuple[str, str], str] = {
        ("official_oa", "test_connection"): "GET https://openapi.zalo.me/v3.0/oa/getoa",
        ("official_oa", "send_text"): "POST https://openapi.zalo.me/v3.0/oa/message/cs",
        ("official_oa", "get_recent_messages"): "GET https://openapi.zalo.me/v2.0/oa/listrecentchat",
        ("official_oa", "upload_file"): "POST https://openapi.zalo.me/v2.0/oa/upload/file",
        ("official_oa", "refresh_access_token"): "POST https://oauth.zaloapp.com/v4/oa/access_token",
        ("zns", "send_text"): "POST https://business.openapi.zalo.me/message/template",
    }

    load_requested = pyqtSignal()
    save_requested = pyqtSignal()
    test_official_requested = pyqtSignal()
    refresh_token_requested = pyqtSignal()
    test_community_requested = pyqtSignal()
    explorer_run_requested = pyqtSignal()
    start_webhook_requested = pyqtSignal()
    stop_webhook_requested = pyqtSignal()
    send_zns_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._explorer_history: list[dict[str, Any]] = []
        self._webhook_events: list[dict[str, Any]] = []
        self._filtered_webhook_events: list[dict[str, Any]] = []

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        self.tab_widget = QTabWidget()
        self.tab_widget.addTab(self._build_center_tab(), "Integration Center")
        self.tab_widget.addTab(self._build_explorer_tab(), "API Explorer")
        self.tab_widget.addTab(self._build_webhook_tab(), "Webhook Monitor")
        self.tab_widget.addTab(self._build_zns_tab(), "Template / ZNS")
        self.tab_widget.addTab(self._build_capability_tab(), "Capability Matrix")
        layout.addWidget(self.tab_widget, 1)

        self._rebuild_explorer_actions()
        self.set_webhook_runtime_status(False, "http://127.0.0.1:8899/")

    def _build_center_tab(self) -> QWidget:
        container = QWidget()
        outer_layout = QVBoxLayout(container)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)
        layout.setSpacing(14)

        self.source_browser = QTextBrowser()
        self.source_browser.setOpenExternalLinks(True)
        self.source_browser.setMaximumHeight(170)
        self.source_browser.setHtml(
            """
            <b>Nguon uu tien</b><br>
            <a href="https://oa.zalo.me/home/resources/library/tinh-nang-mo-rong-nang-cap-zalo-oa_2410156908111809541">Zalo OA OpenAPI va webhook (OA chinh thuc)</a><br>
            <a href="https://openapi.zalo.me/v3.0/oa/getoa">GET /v3.0/oa/getoa</a><br>
            <a href="https://openapi.zalo.me/v3.0/oa/message/cs">POST /v3.0/oa/message/cs</a><br>
            <a href="https://openapi.zalo.me/v2.0/oa/listrecentchat">GET /v2.0/oa/listrecentchat</a><br>
            <a href="https://openapi.zalo.me/v2.0/oa/upload/file">POST /v2.0/oa/upload/file</a><br>
            <a href="https://oauth.zaloapp.com/v4/oa/access_token">POST /v4/oa/access_token</a><br>
            <a href="https://business.openapi.zalo.me/message/template">POST ZNS message/template</a><br><br>
            <b>Nguon cong dong tham khao</b><br>
            <a href="https://github.com/RFS-ADRENO/zca-js">RFS-ADRENO/zca-js</a><br>
            <a href="https://github.com/anhtai1907/n8n-nodes-zalo">anhtai1907/n8n-nodes-zalo</a>
            """
        )
        layout.addWidget(self.source_browser)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)

        official_box = QGroupBox("Official OA")
        official_form = QFormLayout(official_box)
        official_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.official_app_id_input = QLineEdit()
        self.official_oa_id_input = QLineEdit()
        self.official_access_token_input = QLineEdit()
        self.official_refresh_token_input = QLineEdit()
        self.official_secret_key_input = QLineEdit()
        official_form.addRow("App ID", self.official_app_id_input)
        official_form.addRow("OA ID", self.official_oa_id_input)
        official_form.addRow("Access Token", self.official_access_token_input)
        official_form.addRow("Refresh Token", self.official_refresh_token_input)
        official_form.addRow("Secret Key", self.official_secret_key_input)
        self.official_status_label = QLabel("Chua kiem tra.")
        self.official_status_label.setWordWrap(True)
        official_form.addRow("Trang thai", self.official_status_label)
        grid.addWidget(official_box, 0, 0)

        webhook_box = QGroupBox("Webhook")
        webhook_form = QFormLayout(webhook_box)
        webhook_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.webhook_host_input = QLineEdit()
        self.webhook_port_input = QSpinBox()
        self.webhook_port_input.setRange(1, 65535)
        self.webhook_secret_input = QLineEdit()
        self.webhook_header_input = QLineEdit()
        webhook_form.addRow("Bind host", self.webhook_host_input)
        webhook_form.addRow("Bind port", self.webhook_port_input)
        webhook_form.addRow("Secret key", self.webhook_secret_input)
        webhook_form.addRow("Signature header", self.webhook_header_input)
        self.webhook_runtime_label = QLabel("Listener dang dung.")
        self.webhook_runtime_label.setWordWrap(True)
        webhook_form.addRow("Runtime", self.webhook_runtime_label)
        grid.addWidget(webhook_box, 0, 1)

        zns_box = QGroupBox("ZNS")
        zns_form = QFormLayout(zns_box)
        zns_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.zns_app_id_input = QLineEdit()
        self.zns_access_token_input = QLineEdit()
        self.zns_template_id_input = QLineEdit()
        self.zns_tracking_id_input = QLineEdit()
        self.zns_secret_key_input = QLineEdit()
        self.zns_development_checkbox = QCheckBox("Mac dinh gui mode development")
        zns_form.addRow("App ID", self.zns_app_id_input)
        zns_form.addRow("Access Token", self.zns_access_token_input)
        zns_form.addRow("Template ID", self.zns_template_id_input)
        zns_form.addRow("Tracking ID", self.zns_tracking_id_input)
        zns_form.addRow("Secret Key", self.zns_secret_key_input)
        zns_form.addRow("", self.zns_development_checkbox)
        grid.addWidget(zns_box, 1, 0)

        community_box = QGroupBox("Community Adapter")
        community_layout = QVBoxLayout(community_box)
        self.community_note_input = QPlainTextEdit()
        self.community_note_input.setFixedHeight(110)
        self.community_status_label = QLabel("Chua kiem tra.")
        self.community_status_label.setWordWrap(True)
        community_layout.addWidget(QLabel("Risk note"))
        community_layout.addWidget(self.community_note_input)
        community_layout.addWidget(self.community_status_label)
        grid.addWidget(community_box, 1, 1)

        layout.addLayout(grid)

        button_row = QHBoxLayout()
        load_button = QPushButton("Load")
        save_button = QPushButton("Save")
        test_official_button = QPushButton("Test OA")
        refresh_token_button = QPushButton("Refresh Token")
        test_community_button = QPushButton("Test Community")
        load_button.clicked.connect(self.load_requested.emit)
        save_button.clicked.connect(self.save_requested.emit)
        test_official_button.clicked.connect(self.test_official_requested.emit)
        refresh_token_button.clicked.connect(self.refresh_token_requested.emit)
        test_community_button.clicked.connect(self.test_community_requested.emit)
        button_row.addWidget(load_button)
        button_row.addWidget(save_button)
        button_row.addWidget(test_official_button)
        button_row.addWidget(refresh_token_button)
        button_row.addWidget(test_community_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.center_message_label = QLabel("")
        self.center_message_label.setWordWrap(True)
        layout.addWidget(self.center_message_label)
        layout.addStretch(1)

        scroll.setWidget(scroll_content)
        outer_layout.addWidget(scroll)
        return container

    def _build_explorer_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        controls = QGridLayout()
        controls.setHorizontalSpacing(12)
        controls.setVerticalSpacing(10)

        self.adapter_combo = QComboBox()
        self.adapter_combo.addItem("Official OA", "official_oa")
        self.adapter_combo.addItem("ZNS", "zns")
        self.adapter_combo.addItem("Community zca-js", "community_zca")
        self.adapter_combo.addItem("Webhook", "webhook")
        self.adapter_combo.currentIndexChanged.connect(self._rebuild_explorer_actions)

        self.action_combo = QComboBox()
        self.action_combo.currentIndexChanged.connect(self._refresh_explorer_hint)

        self.method_combo = QComboBox()
        self.method_combo.addItems(["GET", "POST", "PUT", "DELETE"])

        self.endpoint_input = QLineEdit()

        controls.addWidget(QLabel("Adapter"), 0, 0)
        controls.addWidget(self.adapter_combo, 0, 1)
        controls.addWidget(QLabel("Action"), 0, 2)
        controls.addWidget(self.action_combo, 0, 3)
        controls.addWidget(QLabel("Method"), 1, 0)
        controls.addWidget(self.method_combo, 1, 1)
        controls.addWidget(QLabel("Endpoint"), 1, 2)
        controls.addWidget(self.endpoint_input, 1, 3)
        layout.addLayout(controls)

        self.explorer_hint_browser = QTextBrowser()
        self.explorer_hint_browser.setMaximumHeight(120)
        self.explorer_hint_browser.setOpenExternalLinks(True)
        layout.addWidget(self.explorer_hint_browser)

        splitter = QSplitter()

        request_panel = QWidget()
        request_layout = QVBoxLayout(request_panel)
        request_layout.addWidget(QLabel("Payload JSON"))
        self.explorer_payload_editor = QPlainTextEdit()
        self.explorer_payload_editor.setPlaceholderText("{}")
        request_layout.addWidget(self.explorer_payload_editor, 1)

        request_buttons = QHBoxLayout()
        run_button = QPushButton("Gui request")
        clear_button = QPushButton("Xoa response")
        run_button.clicked.connect(self.explorer_run_requested.emit)
        clear_button.clicked.connect(lambda: self.explorer_response_view.clear())
        request_buttons.addWidget(run_button)
        request_buttons.addWidget(clear_button)
        request_buttons.addStretch(1)
        request_layout.addLayout(request_buttons)

        response_panel = QWidget()
        response_layout = QVBoxLayout(response_panel)
        response_layout.addWidget(QLabel("Raw response"))
        self.explorer_response_view = QPlainTextEdit()
        self.explorer_response_view.setReadOnly(True)
        response_layout.addWidget(self.explorer_response_view, 1)

        splitter.addWidget(request_panel)
        splitter.addWidget(response_panel)
        splitter.setSizes([520, 740])
        layout.addWidget(splitter, 1)

        self.explorer_message_label = QLabel("")
        self.explorer_message_label.setWordWrap(True)
        layout.addWidget(self.explorer_message_label)

        layout.addWidget(QLabel("Lich su test"))
        self.explorer_history_table = QTableWidget(0, 5)
        self.explorer_history_table.setHorizontalHeaderLabels(["Thoi gian", "Adapter", "Action", "OK", "Request URL"])
        self.explorer_history_table.horizontalHeader().setStretchLastSection(True)
        self.explorer_history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.explorer_history_table.verticalHeader().setVisible(False)
        self.explorer_history_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.explorer_history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.explorer_history_table.itemSelectionChanged.connect(self._load_selected_history)
        layout.addWidget(self.explorer_history_table, 1)
        return page

    def _build_webhook_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        self.webhook_state_label = QLabel("Listener: stopped")
        self.webhook_url_label = QLabel("URL: http://127.0.0.1:8899/")
        top_row.addWidget(self.webhook_state_label)
        top_row.addWidget(self.webhook_url_label)
        top_row.addStretch(1)
        layout.addLayout(top_row)

        button_row = QHBoxLayout()
        self.webhook_start_button = QPushButton("Start listener")
        self.webhook_stop_button = QPushButton("Stop listener")
        clear_button = QPushButton("Clear events")
        export_button = QPushButton("Export JSON")
        self.webhook_start_button.clicked.connect(self.start_webhook_requested.emit)
        self.webhook_stop_button.clicked.connect(self.stop_webhook_requested.emit)
        clear_button.clicked.connect(self.clear_webhook_events)
        export_button.clicked.connect(self.export_webhook_events)
        button_row.addWidget(self.webhook_start_button)
        button_row.addWidget(self.webhook_stop_button)
        button_row.addWidget(clear_button)
        button_row.addWidget(export_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        filter_row = QHBoxLayout()
        self.webhook_filter_input = QLineEdit()
        self.webhook_filter_input.setPlaceholderText("Loc theo event type...")
        self.webhook_filter_input.textChanged.connect(self._render_webhook_events)
        self.webhook_signature_filter = QComboBox()
        self.webhook_signature_filter.addItem("Tat ca", "all")
        self.webhook_signature_filter.addItem("Signature pass", "pass")
        self.webhook_signature_filter.addItem("Signature fail", "fail")
        self.webhook_signature_filter.currentIndexChanged.connect(self._render_webhook_events)
        filter_row.addWidget(QLabel("Loc event"))
        filter_row.addWidget(self.webhook_filter_input, 1)
        filter_row.addWidget(QLabel("Signature"))
        filter_row.addWidget(self.webhook_signature_filter)
        layout.addLayout(filter_row)

        splitter = QSplitter()

        self.webhook_table = QTableWidget(0, 3)
        self.webhook_table.setHorizontalHeaderLabels(["Thoi gian", "Event type", "Signature"])
        self.webhook_table.horizontalHeader().setStretchLastSection(True)
        self.webhook_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.webhook_table.verticalHeader().setVisible(False)
        self.webhook_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.webhook_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.webhook_table.itemSelectionChanged.connect(self._show_selected_webhook_payload)

        payload_panel = QWidget()
        payload_layout = QVBoxLayout(payload_panel)
        payload_layout.addWidget(QLabel("Raw JSON"))
        self.webhook_payload_view = QPlainTextEdit()
        self.webhook_payload_view.setReadOnly(True)
        payload_layout.addWidget(self.webhook_payload_view, 1)

        splitter.addWidget(self.webhook_table)
        splitter.addWidget(payload_panel)
        splitter.setSizes([520, 760])
        layout.addWidget(splitter, 1)

        self.webhook_message_label = QLabel(
            "Luu y: neu can nhan webhook tu internet, hay dat reverse proxy / tunnel va doi bind host phu hop."
        )
        self.webhook_message_label.setWordWrap(True)
        layout.addWidget(self.webhook_message_label)
        return page

    def _build_zns_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.zns_phone_input = QLineEdit()
        self.zns_send_template_input = QLineEdit()
        self.zns_send_tracking_input = QLineEdit()
        self.zns_send_dev_checkbox = QCheckBox("Gui che do development")
        self.zns_payload_editor = QPlainTextEdit()
        self.zns_payload_editor.setFixedHeight(180)
        self.zns_payload_editor.setPlaceholderText('{\n  "customer_name": "Demo"\n}')
        form.addRow("Phone / UID", self.zns_phone_input)
        form.addRow("Template ID", self.zns_send_template_input)
        form.addRow("Tracking ID", self.zns_send_tracking_input)
        form.addRow("", self.zns_send_dev_checkbox)
        form.addRow("Template Data JSON", self.zns_payload_editor)
        layout.addLayout(form)

        button_row = QHBoxLayout()
        send_button = QPushButton("Gui test ZNS")
        send_button.clicked.connect(self.send_zns_requested.emit)
        button_row.addWidget(send_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.zns_message_label = QLabel("")
        self.zns_message_label.setWordWrap(True)
        layout.addWidget(self.zns_message_label)

        layout.addWidget(QLabel("Raw response"))
        self.zns_response_view = QPlainTextEdit()
        self.zns_response_view.setReadOnly(True)
        layout.addWidget(self.zns_response_view, 1)
        return page

    def _build_capability_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)
        note = QLabel(
            "Bang nay giup doi chieu nhanh giua OA chinh thuc, ZNS, Webhook va nguon cong dong de UI khong phu thuoc 1 backend."
        )
        note.setWordWrap(True)
        layout.addWidget(note)

        self.capability_table = QTableWidget(0, 8)
        self.capability_table.setHorizontalHeaderLabels(
            [
                "Adapter",
                "Nguon",
                "Test",
                "Gui text",
                "Recent messages",
                "Upload file",
                "List groups",
                "Risk / Note",
            ]
        )
        self.capability_table.horizontalHeader().setStretchLastSection(True)
        self.capability_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.capability_table.verticalHeader().setVisible(False)
        self.capability_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.capability_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.capability_table, 1)
        return page

    def load_settings(self, settings: IntegrationSettings) -> None:
        official = settings.official_oa
        self.official_app_id_input.setText(str(official.get("app_id") or ""))
        self.official_oa_id_input.setText(str(official.get("oa_id") or ""))
        self.official_access_token_input.setText(str(official.get("access_token") or ""))
        self.official_refresh_token_input.setText(str(official.get("refresh_token") or ""))
        self.official_secret_key_input.setText(str(official.get("secret_key") or ""))

        webhook = settings.webhook
        self.webhook_host_input.setText(str(webhook.get("bind_host") or "127.0.0.1"))
        self.webhook_port_input.setValue(int(webhook.get("bind_port") or 8899))
        self.webhook_secret_input.setText(str(webhook.get("secret_key") or ""))
        self.webhook_header_input.setText(str(webhook.get("expected_header") or "X-ZEvent-Signature"))

        zns = settings.zns
        self.zns_app_id_input.setText(str(zns.get("app_id") or ""))
        self.zns_access_token_input.setText(str(zns.get("access_token") or ""))
        self.zns_template_id_input.setText(str(zns.get("template_id") or ""))
        self.zns_tracking_id_input.setText(str(zns.get("tracking_id") or ""))
        self.zns_secret_key_input.setText(str(zns.get("secret_key") or ""))
        self.zns_development_checkbox.setChecked(bool(zns.get("development_mode", True)))

        self.zns_send_template_input.setText(str(zns.get("template_id") or ""))
        self.zns_send_tracking_input.setText(str(zns.get("tracking_id") or ""))
        self.zns_send_dev_checkbox.setChecked(bool(zns.get("development_mode", True)))

        self.community_note_input.setPlainText(str(settings.community_zca.get("risk_note") or ""))
        self._explorer_history = list(settings.explorer_history)
        self._render_history()
        self.set_center_message("Da tai cau hinh integration.", error=False)

    def collect_settings(self) -> IntegrationSettings:
        return IntegrationSettings(
            official_oa={
                "app_id": self.official_app_id_input.text().strip(),
                "oa_id": self.official_oa_id_input.text().strip(),
                "access_token": self.official_access_token_input.text().strip(),
                "refresh_token": self.official_refresh_token_input.text().strip(),
                "secret_key": self.official_secret_key_input.text().strip(),
            },
            zns={
                "app_id": self.zns_app_id_input.text().strip(),
                "template_id": self.zns_template_id_input.text().strip(),
                "tracking_id": self.zns_tracking_id_input.text().strip(),
                "access_token": self.zns_access_token_input.text().strip(),
                "secret_key": self.zns_secret_key_input.text().strip(),
                "development_mode": self.zns_development_checkbox.isChecked(),
            },
            webhook={
                "bind_host": self.webhook_host_input.text().strip() or "127.0.0.1",
                "bind_port": int(self.webhook_port_input.value()),
                "secret_key": self.webhook_secret_input.text().strip(),
                "expected_header": self.webhook_header_input.text().strip() or "X-ZEvent-Signature",
            },
            community_zca={"risk_note": self.community_note_input.toPlainText().strip()},
            explorer_history=list(self._explorer_history),
        )

    def set_center_message(self, text: str, error: bool = False) -> None:
        self._set_message(self.center_message_label, vi(text), error)

    def set_explorer_message(self, text: str, error: bool = False) -> None:
        self._set_message(self.explorer_message_label, vi(text), error)

    def set_zns_message(self, text: str, error: bool = False) -> None:
        self._set_message(self.zns_message_label, vi(text), error)

    def set_webhook_message(self, text: str, error: bool = False) -> None:
        self._set_message(self.webhook_message_label, vi(text), error)

    def set_official_status(self, text: str, ok: bool) -> None:
        self._set_message(self.official_status_label, vi(text), not ok)

    def set_community_status(self, text: str, ok: bool) -> None:
        self._set_message(self.community_status_label, vi(text), not ok)

    def set_webhook_runtime_status(self, running: bool, url: str) -> None:
        self.webhook_state_label.setText(vi(f"Listener: {'running' if running else 'stopped'}"))
        self.webhook_url_label.setText(f"URL: {url}")
        self.webhook_runtime_label.setText(vi(f"{'Dang nghe' if running else 'Dang dung'} tai {url}"))
        self.webhook_start_button.setEnabled(not running)
        self.webhook_stop_button.setEnabled(running)

    def explorer_request_context(self) -> dict[str, str]:
        return {
            "adapter_id": str(self.adapter_combo.currentData() or "official_oa"),
            "action": str(self.action_combo.currentData() or "test_connection"),
            "method": self.method_combo.currentText().strip().upper(),
            "endpoint": self.endpoint_input.text().strip(),
            "payload_text": self.explorer_payload_editor.toPlainText(),
        }

    def show_explorer_response(self, response_text: str, ok: bool, meta: str = "") -> None:
        prefix = "Thanh cong" if ok else "That bai"
        self.explorer_response_view.setPlainText(response_text)
        self.set_explorer_message(f"{prefix}. {meta}".strip(), error=not ok)

    def add_history_entry(self, item: dict[str, Any]) -> None:
        self._explorer_history.insert(0, item)
        self._explorer_history = self._explorer_history[:50]
        self._render_history()

    def set_capability_rows(self, rows: list[dict[str, str]]) -> None:
        self.capability_table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            values = [
                row.get("adapter", "-"),
                row.get("official", "-"),
                row.get("test_connection", "-"),
                row.get("send_text", "-"),
                row.get("get_recent_messages", "-"),
                row.get("upload_file", "-"),
                row.get("list_groups", "-"),
                row.get("risk", "-"),
            ]
            for column, value in enumerate(values):
                self.capability_table.setItem(row_index, column, QTableWidgetItem(value))

    def zns_request_context(self) -> dict[str, str]:
        return {
            "phone": self.zns_phone_input.text().strip(),
            "template_id": self.zns_send_template_input.text().strip(),
            "tracking_id": self.zns_send_tracking_input.text().strip(),
            "payload_text": self.zns_payload_editor.toPlainText(),
            "development_mode": "true" if self.zns_send_dev_checkbox.isChecked() else "false",
        }

    def show_zns_response(self, response_text: str, ok: bool, meta: str = "") -> None:
        self.zns_response_view.setPlainText(response_text)
        self.set_zns_message(vi(meta or ("Gui ZNS thanh cong." if ok else "Gui ZNS that bai.")), error=not ok)

    def add_webhook_event(self, event: WebhookEvent) -> None:
        self._webhook_events.insert(
            0,
            {
                "timestamp": event.timestamp,
                "event_type": event.event_type,
                "signature_valid": event.signature_valid,
                "raw_json": event.raw_json,
            },
        )
        self._webhook_events = self._webhook_events[:500]
        self._render_webhook_events()

    def clear_webhook_events(self) -> None:
        self._webhook_events.clear()
        self._filtered_webhook_events.clear()
        self.webhook_table.setRowCount(0)
        self.webhook_payload_view.clear()
        self.set_webhook_message("Da xoa danh sach event webhook.", error=False)

    def export_webhook_events(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export webhook events", "webhook_events.json", "JSON files (*.json)")
        if not path:
            return
        import json

        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self._webhook_events, handle, indent=2, ensure_ascii=False)
        self.set_webhook_message(f"Da export webhook events ra {path}", error=False)

    def _render_history(self) -> None:
        self.explorer_history_table.setRowCount(len(self._explorer_history))
        for row_index, item in enumerate(self._explorer_history):
            values = [
                str(item.get("timestamp") or "-"),
                str(item.get("adapter") or "-"),
                str(item.get("action") or "-"),
                "Yes" if item.get("ok") else "No",
                str(item.get("request_url") or "-"),
            ]
            for column, value in enumerate(values):
                self.explorer_history_table.setItem(row_index, column, QTableWidgetItem(value))

    def _load_selected_history(self) -> None:
        current_row = self.explorer_history_table.currentRow()
        if current_row < 0 or current_row >= len(self._explorer_history):
            return
        item = self._explorer_history[current_row]
        adapter_id = str(item.get("adapter_id") or "official_oa")
        action = str(item.get("action_id") or "test_connection")
        self._set_combo_by_data(self.adapter_combo, adapter_id)
        self._rebuild_explorer_actions()
        self._set_combo_by_data(self.action_combo, action)
        self.explorer_payload_editor.setPlainText(str(item.get("payload") or ""))
        self.explorer_response_view.setPlainText(str(item.get("response_text") or ""))
        self._refresh_explorer_hint()

    def _rebuild_explorer_actions(self) -> None:
        adapter_id = str(self.adapter_combo.currentData() or "official_oa")
        current_action = str(self.action_combo.currentData() or "")
        self.action_combo.blockSignals(True)
        self.action_combo.clear()
        for action_id, label in self.ACTION_OPTIONS.get(adapter_id, []):
            self.action_combo.addItem(label, action_id)
        self.action_combo.blockSignals(False)
        if current_action:
            self._set_combo_by_data(self.action_combo, current_action)
        self._refresh_explorer_hint()

    def _refresh_explorer_hint(self) -> None:
        adapter_id = str(self.adapter_combo.currentData() or "official_oa")
        action = str(self.action_combo.currentData() or "test_connection")
        hint = self.ACTION_HINTS.get((adapter_id, action), "{}")
        endpoint = self.ACTION_ENDPOINTS.get((adapter_id, action), "")
        is_custom = action == "custom_request"
        self.method_combo.setEnabled(is_custom)
        self.endpoint_input.setReadOnly(not is_custom)
        if is_custom:
            self.endpoint_input.setPlaceholderText("Nhap endpoint day du")
            if not self.endpoint_input.text().strip():
                self.endpoint_input.clear()
        else:
            self.endpoint_input.setText(endpoint)
        self.explorer_hint_browser.setHtml(
            f"<b>Huong dan</b><br><pre>{hint}</pre>"
            + (f"<br><b>Route</b><br>{endpoint}" if endpoint else "")
        )
        if not self.explorer_payload_editor.toPlainText().strip():
            self.explorer_payload_editor.setPlainText(hint if hint.startswith("{") else "{}")

    def _render_webhook_events(self) -> None:
        keyword = self.webhook_filter_input.text().strip().lower()
        signature_filter = str(self.webhook_signature_filter.currentData() or "all")
        filtered: list[dict[str, Any]] = []
        for event in self._webhook_events:
            event_type = str(event.get("event_type") or "").lower()
            if keyword and keyword not in event_type:
                continue
            signature_valid = bool(event.get("signature_valid"))
            if signature_filter == "pass" and not signature_valid:
                continue
            if signature_filter == "fail" and signature_valid:
                continue
            filtered.append(event)

        self._filtered_webhook_events = filtered
        self.webhook_table.setRowCount(len(filtered))
        for row_index, event in enumerate(filtered):
            values = [
                str(event.get("timestamp") or "-"),
                str(event.get("event_type") or "-"),
                "PASS" if event.get("signature_valid") else "FAIL",
            ]
            for column, value in enumerate(values):
                self.webhook_table.setItem(row_index, column, QTableWidgetItem(value))

    def _show_selected_webhook_payload(self) -> None:
        current_row = self.webhook_table.currentRow()
        if current_row < 0 or current_row >= len(self._filtered_webhook_events):
            return
        event = self._filtered_webhook_events[current_row]
        self.webhook_payload_view.setPlainText(str(event.get("raw_json") or ""))

    def _set_message(self, label: QLabel, text: str, error: bool) -> None:
        label.setStyleSheet(f"color:{'#dc2626' if error else '#0f766e'}; font-weight:600;")
        label.setText(text)

    def _set_combo_by_data(self, combo: QComboBox, target: str) -> None:
        for index in range(combo.count()):
            if str(combo.itemData(index)) == target:
                combo.setCurrentIndex(index)
                return
