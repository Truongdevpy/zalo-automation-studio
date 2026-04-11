from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.log_service import LogEntry, LogService
from core.localization import vi


class LogPage(QWidget):
    clear_requested = pyqtSignal()

    def __init__(self, log_service: LogService, max_entries: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.log_service = log_service
        self.max_entries = max_entries
        self.all_entries: list[LogEntry] = []
        self.stderr_entries: list[LogEntry] = []

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        tool_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tim kiem log...")
        self.search_input.textChanged.connect(self.render)

        self.auto_scroll_checkbox = QCheckBox("Auto scroll")
        self.auto_scroll_checkbox.setChecked(True)

        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.clear_logs)

        export_button = QPushButton("Export")
        export_button.clicked.connect(self.export_logs)

        tool_row.addWidget(QLabel("Loc"))
        tool_row.addWidget(self.search_input, 1)
        tool_row.addWidget(self.auto_scroll_checkbox)
        tool_row.addWidget(clear_button)
        tool_row.addWidget(export_button)
        layout.addLayout(tool_row)

        self.stdout_view = QTextEdit()
        self.stdout_view.setReadOnly(True)
        self.stdout_view.setObjectName("logViewer")

        self.stderr_view = QTextEdit()
        self.stderr_view.setReadOnly(True)
        self.stderr_view.setObjectName("stderrViewer")
        self.stderr_view.setMaximumHeight(220)

        layout.addWidget(QLabel("Log realtime"))
        layout.addWidget(self.stdout_view, 1)
        layout.addWidget(QLabel("stderr / loi"))
        layout.addWidget(self.stderr_view)

    def set_max_entries(self, max_entries: int) -> None:
        self.max_entries = max_entries
        self._trim()
        self.render()

    def add_entry(self, entry: LogEntry) -> None:
        self.all_entries.append(entry)
        if entry.stream == "STDERR" or entry.stream == "SYSTEM" and entry.level.value == "ERROR":
            self.stderr_entries.append(entry)
        self._trim()
        self.render()

    def clear_logs(self) -> None:
        self.all_entries.clear()
        self.stderr_entries.clear()
        self.stdout_view.clear()
        self.stderr_view.clear()
        self.clear_requested.emit()

    def export_logs(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, vi("Export log"), str(Path.cwd() / "desktop_logs.txt"), "Text files (*.txt)")
        if not path:
            return
        Path(path).write_text(self.log_service.export_entries(self.filtered_entries()), encoding="utf-8")

    def filtered_entries(self) -> list[LogEntry]:
        keyword = self.search_input.text().strip().lower()
        if not keyword:
            return list(self.all_entries)
        return [entry for entry in self.all_entries if keyword in entry.message.lower()]

    def render(self) -> None:
        filtered = self.filtered_entries()
        stderr_filtered = [entry for entry in self.stderr_entries if entry in filtered]
        self.stdout_view.setHtml("<br>".join(self.log_service.entry_to_html(entry) for entry in filtered))
        self.stderr_view.setHtml("<br>".join(self.log_service.entry_to_html(entry) for entry in stderr_filtered))
        if self.auto_scroll_checkbox.isChecked():
            self.stdout_view.verticalScrollBar().setValue(self.stdout_view.verticalScrollBar().maximum())
            self.stderr_view.verticalScrollBar().setValue(self.stderr_view.verticalScrollBar().maximum())

    def _trim(self) -> None:
        if len(self.all_entries) > self.max_entries:
            self.all_entries = self.all_entries[-self.max_entries :]
        if len(self.stderr_entries) > self.max_entries:
            self.stderr_entries = self.stderr_entries[-self.max_entries :]
