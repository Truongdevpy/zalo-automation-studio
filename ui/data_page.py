from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.data_service import DataSnapshot
from core.localization import vi
from core.utils import format_bytes


class DataPage(QWidget):
    refresh_requested = pyqtSignal()
    backup_requested = pyqtSignal()
    cleanup_requested = pyqtSignal()
    open_selected_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        stats_layout = QGridLayout()
        self.links_label = QLabel("--")
        self.groups_label = QLabel("--")
        self.joined_label = QLabel("--")
        self.sqlite_label = QLabel("--")
        self.cache_label = QLabel("--")
        self.data_size_label = QLabel("--")

        items = [
            ("So link all_zalo_links.txt", self.links_label),
            ("So group groups.txt", self.groups_label),
            ("So nhom da tham gia", self.joined_label),
            ("SQLite users / threads", self.sqlite_label),
            ("message_cache.json", self.cache_label),
            ("Tong dung luong data/", self.data_size_label),
        ]
        for index, (title, label) in enumerate(items):
            title_label = QLabel(title)
            stats_layout.addWidget(title_label, index, 0)
            stats_layout.addWidget(label, index, 1)
        layout.addLayout(stats_layout)

        button_row = QHBoxLayout()
        refresh_button = QPushButton("Lam moi")
        backup_button = QPushButton("Backup")
        cleanup_button = QPushButton("Don cache/log tam")
        open_selected_button = QPushButton("Mo file dang chon")

        refresh_button.clicked.connect(self.refresh_requested.emit)
        backup_button.clicked.connect(self.backup_requested.emit)
        cleanup_button.clicked.connect(self.cleanup_requested.emit)
        open_selected_button.clicked.connect(self._emit_open_selected)

        button_row.addWidget(refresh_button)
        button_row.addWidget(backup_button)
        button_row.addWidget(cleanup_button)
        button_row.addWidget(open_selected_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["File", "Ton tai", "Kich thuoc", "Cap nhat", "Chi tiet"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemDoubleClicked.connect(lambda _item: self._emit_open_selected())
        layout.addWidget(self.table, 1)

    def set_snapshot(self, snapshot: DataSnapshot) -> None:
        self.links_label.setText(str(snapshot.links_count) if snapshot.links_count is not None else "-")
        self.groups_label.setText(str(snapshot.groups_count) if snapshot.groups_count is not None else "-")
        self.joined_label.setText(str(snapshot.joined_groups_count) if snapshot.joined_groups_count is not None else "-")
        users = snapshot.users_count if snapshot.users_count is not None else "-"
        threads = snapshot.threads_count if snapshot.threads_count is not None else "-"
        self.sqlite_label.setText(f"{users} / {threads}")
        self.cache_label.setText(snapshot.message_cache_size)
        self.data_size_label.setText(snapshot.data_dir_size)

        self.table.setRowCount(len(snapshot.files))
        for row, state in enumerate(snapshot.files):
            values = [
                str(state.path),
                vi("Co") if state.exists else vi("Khong"),
                format_bytes(state.size_bytes) if state.exists else "-",
                state.modified_at,
                vi(state.detail),
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))

    def _emit_open_selected(self) -> None:
        current_row = self.table.currentRow()
        if current_row < 0:
            return
        item = self.table.item(current_row, 0)
        if item is None:
            return
        self.open_selected_requested.emit(item.text())
