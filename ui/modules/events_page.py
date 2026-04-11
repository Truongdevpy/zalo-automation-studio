from __future__ import annotations

import json
from typing import Any, Iterable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)

from core.account_service import SessionProfile
from core.localization import vi


class EventsPage(QWidget):
    start_requested = pyqtSignal(str, object)
    stop_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._events: list[dict[str, Any]] = []

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        controls_box = QGroupBox("Realtime events")
        controls_layout = QVBoxLayout(controls_box)

        top_row = QHBoxLayout()
        self.profile_combo = QComboBox()
        self.message_checkbox = QCheckBox("message")
        self.reaction_checkbox = QCheckBox("reaction")
        self.undo_checkbox = QCheckBox("undo")
        self.group_event_checkbox = QCheckBox("group_event")
        self.message_checkbox.setChecked(True)
        self.group_event_checkbox.setChecked(True)
        top_row.addWidget(QLabel("Profile"))
        top_row.addWidget(self.profile_combo)
        for checkbox in [self.message_checkbox, self.reaction_checkbox, self.undo_checkbox, self.group_event_checkbox]:
            top_row.addWidget(checkbox)
        top_row.addStretch(1)
        controls_layout.addLayout(top_row)

        button_row = QHBoxLayout()
        self.start_button = QPushButton("Bat listener")
        self.stop_button = QPushButton("Dung listener")
        self.clear_button = QPushButton("Xoa events")
        self.start_button.clicked.connect(lambda: self.start_requested.emit(self.current_profile_name(), self.selected_listeners()))
        self.stop_button.clicked.connect(self.stop_requested.emit)
        self.clear_button.clicked.connect(self.clear_events)
        button_row.addWidget(self.start_button)
        button_row.addWidget(self.stop_button)
        button_row.addWidget(self.clear_button)
        button_row.addStretch(1)
        controls_layout.addLayout(button_row)
        layout.addWidget(controls_box)

        self.status_label = QLabel("Listener dang dung.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        splitter = QSplitter()
        self.event_table = QTableWidget(0, 4)
        self.event_table.setHorizontalHeaderLabels(["Thoi gian", "Listener", "Tom tat", "Thread/User"])
        self.event_table.horizontalHeader().setStretchLastSection(True)
        self.event_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.event_table.verticalHeader().setVisible(False)
        self.event_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.event_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.event_table.itemSelectionChanged.connect(self._show_selected_payload)
        splitter.addWidget(self.event_table)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(QLabel("Raw event"))
        self.payload_view = QPlainTextEdit()
        self.payload_view.setReadOnly(True)
        right_layout.addWidget(self.payload_view, 1)
        right_layout.addWidget(QLabel("stderr"))
        self.stderr_view = QPlainTextEdit()
        self.stderr_view.setReadOnly(True)
        right_layout.addWidget(self.stderr_view, 1)
        splitter.addWidget(right_panel)
        splitter.setSizes([700, 580])
        layout.addWidget(splitter, 1)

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

    def selected_listeners(self) -> list[str]:
        selected: list[str] = []
        if self.message_checkbox.isChecked():
            selected.append("message")
        if self.reaction_checkbox.isChecked():
            selected.append("reaction")
        if self.undo_checkbox.isChecked():
            selected.append("undo")
        if self.group_event_checkbox.isChecked():
            selected.append("group_event")
        return selected or ["message"]

    def add_event(self, payload: dict[str, Any]) -> None:
        data = payload.get("data")
        summary = self._summary_from_data(data)
        thread_hint = self._thread_hint(data)
        self._events.insert(
            0,
            {
                "timestamp": str(payload.get("timestamp") or "-"),
                "listener": str(payload.get("listener") or "-"),
                "summary": summary,
                "thread_hint": thread_hint,
                "raw": payload,
            },
        )
        self._events = self._events[:1000]
        self._render_events()

    def append_stderr(self, text: str) -> None:
        current = self.stderr_view.toPlainText().strip()
        self.stderr_view.setPlainText((current + "\n" + text).strip())
        self.stderr_view.verticalScrollBar().setValue(self.stderr_view.verticalScrollBar().maximum())

    def clear_events(self) -> None:
        self._events.clear()
        self.event_table.setRowCount(0)
        self.payload_view.clear()
        self.stderr_view.clear()
        self.set_status(vi("Da xoa danh sach event."), error=False)

    def set_status(self, text: str, *, error: bool = False) -> None:
        self.status_label.setStyleSheet(f"color:{'#dc2626' if error else '#0f766e'}; font-weight:600;")
        self.status_label.setText(vi(text))

    def set_listener_running(self, running: bool) -> None:
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)

    def _render_events(self) -> None:
        self.event_table.setRowCount(len(self._events))
        for row_index, item in enumerate(self._events):
            for column, value in enumerate([item["timestamp"], item["listener"], item["summary"], item["thread_hint"]]):
                self.event_table.setItem(row_index, column, QTableWidgetItem(str(value)))

    def _show_selected_payload(self) -> None:
        row = self.event_table.currentRow()
        if row < 0 or row >= len(self._events):
            return
        self.payload_view.setPlainText(json.dumps(self._events[row]["raw"], ensure_ascii=False, indent=2))

    def _summary_from_data(self, data: object) -> str:
        if isinstance(data, dict):
            for key in ["content", "msg", "message", "type", "action"]:
                if key in data and data.get(key):
                    return str(data.get(key))
        return str(type(data).__name__)

    def _thread_hint(self, data: object) -> str:
        if not isinstance(data, dict):
            return "-"
        values = []
        for key in ["threadId", "thread_id", "gid", "uid", "senderId", "fromId"]:
            if key in data and data.get(key):
                values.append(str(data.get(key)))
        return " | ".join(values) if values else "-"
