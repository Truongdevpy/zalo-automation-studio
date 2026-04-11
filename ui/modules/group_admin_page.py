from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Callable, Iterable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.account_service import SessionProfile
from core.localization import vi
from core.zca_manifest import ZCA_METHOD_SPECS
from ui.modules.common import MethodCatalogWidget, build_page_splitter, build_wrapped_button_widget, format_payload


class GroupAdminPage(QWidget):
    execute_requested = pyqtSignal(str, str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(12)

        quick_box = QGroupBox("Quan tri nhom")
        quick_layout = QGridLayout(quick_box)
        quick_layout.setContentsMargins(14, 18, 14, 14)
        quick_layout.setHorizontalSpacing(10)
        quick_layout.setVerticalSpacing(10)

        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(220)
        self.profile_combo.setMinimumHeight(38)
        self.group_id_input = QLineEdit()
        self.group_id_input.setPlaceholderText("Group ID")
        self.group_id_input.setMinimumWidth(320)
        self.group_id_input.setMinimumHeight(38)
        self.user_ids_input = QLineEdit()
        self.user_ids_input.setPlaceholderText("UID, cach nhau boi dau phay")
        self.user_ids_input.setMinimumHeight(38)
        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText("Noi dung ghi chu")
        self.note_input.setMinimumHeight(38)
        self.settings_input = QPlainTextEdit()
        self.settings_input.setPlaceholderText('{"lockSendMsg": false}')
        self.settings_input.setMinimumHeight(120)
        self.poll_input = QPlainTextEdit()
        self.poll_input.setPlaceholderText('{"question": "Ban chon?", "options": ["A", "B"]}')
        self.poll_input.setMinimumHeight(120)
        self.reminder_input = QPlainTextEdit()
        self.reminder_input.setPlainText(
            format_payload(
                {
                    "title": "Hop nhom",
                    "timestamp": int((datetime.now() + timedelta(days=1)).timestamp() * 1000),
                }
            )
        )
        self.reminder_input.setMinimumHeight(130)
        self.profile_hint_label = QLabel("Nhap ID nhom, UID va du lieu JSON roi chon thao tac quan tri phu hop.")
        self.profile_hint_label.setWordWrap(True)

        quick_layout.setColumnStretch(1, 1)
        quick_layout.setColumnStretch(3, 1)
        quick_layout.setRowMinimumHeight(3, 120)
        quick_layout.setRowMinimumHeight(5, 120)
        quick_layout.setRowMinimumHeight(6, 130)
        quick_layout.setRowMinimumHeight(7, 56)

        quick_layout.addWidget(QLabel("Profile"), 0, 0)
        quick_layout.addWidget(self.profile_combo, 0, 1)
        quick_layout.addWidget(QLabel("ID nhom"), 0, 2)
        quick_layout.addWidget(self.group_id_input, 0, 3)
        quick_layout.addWidget(self.profile_hint_label, 1, 0, 1, 4)
        quick_layout.addWidget(QLabel("UID"), 2, 0)
        quick_layout.addWidget(self.user_ids_input, 2, 1, 1, 3)
        quick_layout.addWidget(QLabel("Settings"), 3, 0)
        quick_layout.addWidget(self.settings_input, 3, 1, 1, 3)
        quick_layout.addWidget(QLabel("Note"), 4, 0)
        quick_layout.addWidget(self.note_input, 4, 1, 1, 3)
        quick_layout.addWidget(QLabel("Poll"), 5, 0)
        quick_layout.addWidget(self.poll_input, 5, 1, 1, 3)
        quick_layout.addWidget(QLabel("Reminder"), 6, 0)
        quick_layout.addWidget(self.reminder_input, 6, 1, 1, 3)

        actions = [
            ("Pending members", "getPendingGroupMembers", lambda: [self.group_id_input.text().strip()]),
            ("Blocked members", "getGroupBlockedMember", lambda: [{}, self.group_id_input.text().strip()]),
            ("Enable link", "enableGroupLink", lambda: [self.group_id_input.text().strip()]),
            ("Disable link", "disableGroupLink", lambda: [self.group_id_input.text().strip()]),
            ("Doi chu nhom", "changeGroupOwner", lambda: [self.group_id_input.text().strip(), self.user_ids_input.text().strip()]),
            ("Them deputy", "addGroupDeputy", lambda: [self.group_id_input.text().strip(), self._csv_values(self.user_ids_input.text())]),
            ("Xoa deputy", "removeGroupDeputy", lambda: [self.group_id_input.text().strip(), self._csv_values(self.user_ids_input.text())]),
            ("Cap nhat setting", "updateGroupSettings", lambda: [self.group_id_input.text().strip(), self._json_text(self.settings_input.toPlainText())]),
            ("Tao note", "createNote", lambda: [self.group_id_input.text().strip(), self.note_input.text().strip()]),
            ("Tao poll", "createPoll", lambda: [self.group_id_input.text().strip(), self._json_text(self.poll_input.toPlainText())]),
            ("Tao reminder", "createReminder", lambda: [self.group_id_input.text().strip(), self._json_text(self.reminder_input.toPlainText())]),
        ]
        buttons: list[QPushButton] = []
        for label, method, builder in actions:
            button = QPushButton(label)
            button.clicked.connect(lambda _checked=False, m=method, b=builder: self._emit_safe_action(m, b))
            buttons.append(button)
        quick_layout.addWidget(build_wrapped_button_widget(buttons, columns=3), 7, 0, 1, 4)
        quick_box.setMinimumHeight(820)
        top_layout.addWidget(quick_box)

        self.status_label = QLabel("San sang.")
        self.status_label.setWordWrap(True)
        top_layout.addWidget(self.status_label)

        self.result_view = QPlainTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setMinimumHeight(220)
        top_layout.addWidget(self.result_view)
        top_widget.setMinimumHeight(1140)

        admin_specs = [spec for spec in ZCA_METHOD_SPECS if spec.category == "Quan tri nhom"]
        self.catalog = MethodCatalogWidget(admin_specs, title="Catalog quan tri nhom")
        self.catalog.run_requested.connect(lambda method, args: self.execute_requested.emit(self.current_profile_name(), method, args))
        layout.addWidget(build_page_splitter(top_widget, self.catalog, sizes=(620, 380)), 1)

    def load_profiles(self, profiles: Iterable[SessionProfile]) -> None:
        current = self.profile_combo.currentText()
        self.profile_combo.clear()
        for profile in profiles:
            self.profile_combo.addItem(profile.name, profile.name)
        if self.profile_combo.count() == 0:
            self.profile_combo.addItem("Default", "Default")
        index = self.profile_combo.findText(current)
        if index >= 0:
            self.profile_combo.setCurrentIndex(index)

    def current_profile_name(self) -> str:
        return self.profile_combo.currentText().strip() or "Default"

    def set_status(self, text: str, *, error: bool = False) -> None:
        self.status_label.setStyleSheet(f"color:{'#dc2626' if error else '#0f766e'}; font-weight:600;")
        self.status_label.setText(vi(text))

    def show_result(self, payload: object, *, error: bool = False) -> None:
        self.result_view.setPlainText(format_payload(payload))
        self.set_status(vi("Thanh cong." if not error else "That bai."), error=error)

    def _csv_values(self, text: str) -> list[str]:
        return [item.strip() for item in text.split(",") if item.strip()]

    def _json_text(self, text: str) -> object:
        return json.loads(text or "{}")

    def _emit_safe_action(self, method: str, builder: Callable[[], object]) -> None:
        try:
            args = builder()
        except Exception as error:
            self.set_status(vi(str(error)), error=True)
            return
        self.execute_requested.emit(self.current_profile_name(), method, args)
