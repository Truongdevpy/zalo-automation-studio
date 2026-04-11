from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.account_service import SessionProfile
from core.localization import vi
from core.zca_manifest import DOCS_BASE, ZCA_METHOD_SPECS
from ui.modules.common import MethodCatalogWidget, format_payload


class AdvancedPage(QWidget):
    execute_requested = pyqtSignal(str, str, object)
    run_bulk_requested = pyqtSignal(str, str, float)
    cancel_bulk_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        self.profile_combo = QComboBox()
        layout.addWidget(QLabel("Profile thao tac"))
        layout.addWidget(self.profile_combo)

        self.docs_browser = QTextBrowser()
        self.docs_browser.setOpenExternalLinks(True)
        self.docs_browser.setMaximumHeight(120)
        self.docs_browser.setHtml(
            f"<b>Advanced zca-js</b><br>"
            f"Manifest duoc dong bo theo GitBook, cho phep goi generic gan nhu toan bo method.<br>"
            f"<a href=\"{DOCS_BASE}\">{DOCS_BASE}</a>"
        )
        layout.addWidget(self.docs_browser)

        splitter = QSplitter()
        self.catalog = MethodCatalogWidget(ZCA_METHOD_SPECS, title="Full API Explorer", show_category_filter=True)
        self.catalog.run_requested.connect(lambda method, args: self.execute_requested.emit(self.current_profile_name(), method, args))
        splitter.addWidget(self.catalog)

        bulk_panel = QWidget()
        bulk_layout = QVBoxLayout(bulk_panel)
        bulk_layout.addWidget(QLabel("Bulk jobs JSON"))
        self.bulk_editor = QPlainTextEdit()
        self.bulk_editor.setPlainText(
            format_payload(
                [
                    {
                        "label": "Lay thong tin tai khoan",
                        "method": "fetchAccountInfo",
                        "args": [],
                        "retry_count": 1,
                    },
                    {
                        "label": "Lay danh sach nhom",
                        "method": "getAllGroups",
                        "args": [],
                        "retry_count": 1,
                    },
                ]
            )
        )
        bulk_layout.addWidget(self.bulk_editor, 1)

        row = QHBoxLayout()
        row.addWidget(QLabel("Delay giua jobs (s)"))
        self.delay_spin = QDoubleSpinBox()
        self.delay_spin.setRange(0.0, 30.0)
        self.delay_spin.setSingleStep(0.5)
        self.delay_spin.setValue(1.0)
        row.addWidget(self.delay_spin)
        row.addStretch(1)
        bulk_layout.addLayout(row)

        button_row = QHBoxLayout()
        self.run_bulk_button = QPushButton("Chay bulk queue")
        self.cancel_bulk_button = QPushButton("Huy bulk")
        self.cancel_bulk_button.setEnabled(False)
        self.clear_bulk_button = QPushButton("Xoa ket qua")
        self.run_bulk_button.clicked.connect(lambda: self.run_bulk_requested.emit(self.current_profile_name(), self.bulk_editor.toPlainText(), self.delay_spin.value()))
        self.cancel_bulk_button.clicked.connect(self.cancel_bulk_requested.emit)
        self.clear_bulk_button.clicked.connect(lambda: self.bulk_result_view.clear())
        button_row.addWidget(self.run_bulk_button)
        button_row.addWidget(self.cancel_bulk_button)
        button_row.addWidget(self.clear_bulk_button)
        button_row.addStretch(1)
        bulk_layout.addLayout(button_row)

        self.bulk_progress_bar = QProgressBar()
        self.bulk_progress_bar.setRange(0, 100)
        self.bulk_progress_bar.setValue(0)
        bulk_layout.addWidget(self.bulk_progress_bar)

        self.bulk_progress_label = QLabel("Chua co tien do bulk.")
        self.bulk_progress_label.setWordWrap(True)
        bulk_layout.addWidget(self.bulk_progress_label)

        self.bulk_result_view = QPlainTextEdit()
        self.bulk_result_view.setReadOnly(True)
        bulk_layout.addWidget(self.bulk_result_view, 1)
        splitter.addWidget(bulk_panel)
        splitter.setSizes([900, 540])
        layout.addWidget(splitter, 1)

        self.status_label = QLabel("San sang.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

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
        self.catalog.set_result(payload, error=error)
        self.set_status(vi("Thanh cong." if not error else "That bai."), error=error)

    def show_bulk_result(self, payload: object, *, error: bool = False) -> None:
        self.bulk_result_view.setPlainText(format_payload(payload))
        self.set_bulk_running(False)
        self.set_status(vi("Bulk xong." if not error else "Bulk loi."), error=error)

    def set_bulk_running(self, running: bool) -> None:
        self.run_bulk_button.setEnabled(not running)
        self.cancel_bulk_button.setEnabled(running)
        if not running and self.bulk_progress_bar.value() >= 100:
            self.bulk_progress_label.setText("Bulk queue da hoan tat.")

    def update_bulk_progress(self, payload: object) -> None:
        if not isinstance(payload, dict):
            return
        percent = int(payload.get("percent", 0))
        self.bulk_progress_bar.setValue(max(0, min(percent, 100)))
        self.bulk_progress_label.setText(str(payload.get("detail") or "Dang xu ly bulk queue..."))
