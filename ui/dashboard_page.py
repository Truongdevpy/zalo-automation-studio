from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.process_manager import ProcessSnapshot
from core.localization import vi


class StatusCard(QFrame):
    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("statusCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("statusCardTitle")
        self.value_label = QLabel("--")
        self.value_label.setObjectName("statusCardValue")
        self.note_label = QLabel("")
        self.note_label.setObjectName("statusCardNote")
        self.note_label.setWordWrap(True)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.note_label)

    def update_content(self, value: str, note: str = "") -> None:
        self.value_label.setText(value)
        self.note_label.setText(note)


class DashboardPage(QWidget):
    start_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    restart_requested = pyqtSignal()
    kill_requested = pyqtSignal()
    open_project_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        cards_layout = QGridLayout()
        cards_layout.setHorizontalSpacing(14)
        cards_layout.setVerticalSpacing(14)

        self.status_card = StatusCard("Trang thai bot")
        self.uptime_card = StatusCard("Uptime")
        self.project_card = StatusCard("Project")
        self.error_card = StatusCard("Log loi gan nhat")

        cards_layout.addWidget(self.status_card, 0, 0)
        cards_layout.addWidget(self.uptime_card, 0, 1)
        cards_layout.addWidget(self.project_card, 1, 0)
        cards_layout.addWidget(self.error_card, 1, 1)

        layout.addLayout(cards_layout)

        button_row = QHBoxLayout()
        self.start_button = QPushButton("Start")
        self.stop_button = QPushButton("Stop")
        self.restart_button = QPushButton("Restart")
        self.kill_button = QPushButton("Kill")
        self.open_project_button = QPushButton("Mo project")

        self.start_button.clicked.connect(self.start_requested.emit)
        self.stop_button.clicked.connect(self.stop_requested.emit)
        self.restart_button.clicked.connect(self.restart_requested.emit)
        self.kill_button.clicked.connect(self.kill_requested.emit)
        self.open_project_button.clicked.connect(self.open_project_requested.emit)

        for button in [self.start_button, self.stop_button, self.restart_button, self.kill_button, self.open_project_button]:
            button_row.addWidget(button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.entry_label = QLabel("Entry file: --")
        self.entry_label.setObjectName("infoLine")
        layout.addWidget(self.entry_label)

        self.warning_box = QTextEdit()
        self.warning_box.setReadOnly(True)
        self.warning_box.setObjectName("warningBox")
        self.warning_box.setMinimumHeight(140)
        layout.addWidget(self.warning_box)

    def update_snapshot(self, snapshot: ProcessSnapshot, warning_lines: list[str]) -> None:
        self.status_card.update_content(vi(snapshot.status), vi(f"Last exit code: {snapshot.last_exit_code if snapshot.last_exit_code is not None else '-'}"))
        self.uptime_card.update_content(snapshot.uptime_text, vi("Auto restart se xu ly neu bot crash"))
        self.project_card.update_content(Path(snapshot.project_dir).name, snapshot.project_dir)
        self.error_card.update_content(str(snapshot.recent_error_count), vi(snapshot.last_crash_reason or "Khong co"))
        self.entry_label.setText(vi(f"Entry file: {snapshot.entry_file}"))
        self.warning_box.setPlainText(vi("\n".join(warning_lines) if warning_lines else "Khong co canh bao."))
        self.start_button.setEnabled(not snapshot.is_running)
        self.stop_button.setEnabled(snapshot.is_running)
        self.kill_button.setEnabled(snapshot.is_running)
