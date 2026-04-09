from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.settings_service import AppSettings


class SettingsPage(QWidget):
    save_requested = pyqtSignal()
    reload_requested = pyqtSignal()
    detect_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.project_dir_input = QLineEdit()
        self.node_input = QLineEdit()
        self.entry_combo = QComboBox()
        self.entry_combo.setEditable(True)
        self.auto_restart_checkbox = QCheckBox("Bat auto restart")
        self.max_log_lines_input = QSpinBox()
        self.max_log_lines_input.setRange(200, 10000)
        self.dark_theme_checkbox = QCheckBox("Bat dark theme")

        project_row = QHBoxLayout()
        project_row.addWidget(self.project_dir_input)
        project_browse_button = QPushButton("Chon")
        project_browse_button.clicked.connect(self._browse_project)
        project_row.addWidget(project_browse_button)

        node_row = QHBoxLayout()
        node_row.addWidget(self.node_input)
        node_browse_button = QPushButton("Chon")
        node_browse_button.clicked.connect(self._browse_node)
        node_row.addWidget(node_browse_button)

        form.addRow("Thu muc project", project_row)
        form.addRow("Node executable", node_row)
        form.addRow("Entry file", self.entry_combo)
        form.addRow("So dong log toi da", self.max_log_lines_input)
        layout.addLayout(form)
        layout.addWidget(self.auto_restart_checkbox)
        layout.addWidget(self.dark_theme_checkbox)

        button_row = QHBoxLayout()
        reload_button = QPushButton("Reload")
        detect_button = QPushButton("Detect")
        save_button = QPushButton("Save")
        reload_button.clicked.connect(self.reload_requested.emit)
        detect_button.clicked.connect(self.detect_requested.emit)
        save_button.clicked.connect(self.save_requested.emit)
        button_row.addWidget(reload_button)
        button_row.addWidget(detect_button)
        button_row.addWidget(save_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.message_label = QLabel("")
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)
        layout.addStretch(1)

    def load_settings(self, settings: AppSettings, entry_files: list[str]) -> None:
        self.project_dir_input.setText(settings.project_dir)
        self.node_input.setText(settings.node_executable)
        self.entry_combo.clear()
        self.entry_combo.addItems(entry_files or [settings.entry_file])
        self.entry_combo.setCurrentText(settings.entry_file)
        self.auto_restart_checkbox.setChecked(settings.auto_restart)
        self.max_log_lines_input.setValue(settings.max_log_lines)
        self.dark_theme_checkbox.setChecked(settings.dark_theme)
        self.message_label.setText("")

    def collect_settings(self) -> AppSettings:
        return AppSettings(
            project_dir=self.project_dir_input.text().strip(),
            node_executable=self.node_input.text().strip(),
            entry_file=self.entry_combo.currentText().strip(),
            auto_restart=self.auto_restart_checkbox.isChecked(),
            max_log_lines=int(self.max_log_lines_input.value()),
            dark_theme=self.dark_theme_checkbox.isChecked(),
        )

    def set_message(self, text: str, error: bool = False) -> None:
        self.message_label.setStyleSheet(f"color:{'#dc2626' if error else '#0f766e'}; font-weight:600;")
        self.message_label.setText(text)

    def _browse_project(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Chon thu muc project", self.project_dir_input.text())
        if path:
            self.project_dir_input.setText(path)

    def _browse_node(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Chon Node executable", self.node_input.text())
        if path:
            self.node_input.setText(path)
