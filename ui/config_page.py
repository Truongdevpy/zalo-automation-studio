from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.localization import vi


class ConfigPage(QWidget):
    load_requested = pyqtSignal()
    save_form_requested = pyqtSignal()
    save_raw_requested = pyqtSignal()
    reset_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        splitter = QSplitter()

        form_panel = QWidget()
        form_layout = QVBoxLayout(form_panel)
        form_layout.setSpacing(12)

        fields = QFormLayout()
        fields.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self.prefix_input = QLineEdit()
        self.admin_ids_input = QPlainTextEdit()
        self.admin_ids_input.setFixedHeight(110)
        self.api_keys_input = QPlainTextEdit()
        self.api_keys_input.setFixedHeight(110)
        self.welcome_checkbox = QCheckBox("Bat welcome toggle")
        self.autojoin_checkbox = QCheckBox("Bat autojoin toggle")
        self.antiout_checkbox = QCheckBox("Bat antiout toggle")

        fields.addRow("Prefix", self.prefix_input)
        fields.addRow("Admin IDs", self.admin_ids_input)
        fields.addRow("API keys", self.api_keys_input)
        form_layout.addLayout(fields)
        form_layout.addWidget(self.welcome_checkbox)
        form_layout.addWidget(self.autojoin_checkbox)
        form_layout.addWidget(self.antiout_checkbox)

        form_buttons = QHBoxLayout()
        load_button = QPushButton("Load")
        save_button = QPushButton("Save")
        reset_button = QPushButton("Reset")
        load_button.clicked.connect(self.load_requested.emit)
        save_button.clicked.connect(self.save_form_requested.emit)
        reset_button.clicked.connect(self.reset_requested.emit)
        form_buttons.addWidget(load_button)
        form_buttons.addWidget(save_button)
        form_buttons.addWidget(reset_button)
        form_buttons.addStretch(1)
        form_layout.addLayout(form_buttons)

        self.validation_label = QLabel("")
        self.validation_label.setWordWrap(True)
        self.validation_label.setObjectName("validationLabel")
        form_layout.addWidget(self.validation_label)
        form_layout.addStretch(1)

        raw_panel = QWidget()
        raw_layout = QVBoxLayout(raw_panel)
        self.raw_editor = QPlainTextEdit()
        self.raw_editor.setPlaceholderText("Sua truc tiep toan bo config.yml tai day.")
        self.raw_editor.setObjectName("rawEditor")
        raw_layout.addWidget(self.raw_editor, 1)

        raw_buttons = QHBoxLayout()
        save_raw_button = QPushButton("Save raw YAML")
        save_raw_button.clicked.connect(self.save_raw_requested.emit)
        raw_buttons.addWidget(save_raw_button)
        raw_buttons.addStretch(1)
        raw_layout.addLayout(raw_buttons)

        splitter.addWidget(form_panel)
        splitter.addWidget(raw_panel)
        splitter.setSizes([420, 820])
        layout.addWidget(splitter, 1)

    def load_data(self, data: dict[str, object], raw_text: str) -> None:
        self.prefix_input.setText(str(data.get("prefix") or "/"))
        self.admin_ids_input.setPlainText("\n".join(str(item) for item in data.get("admin_bot", [])))
        self.api_keys_input.setPlainText("\n".join(str(item) for item in data.get("gemini_api_keys", [])))
        self.welcome_checkbox.setChecked(bool(data.get("welcome_enabled", True)))
        self.autojoin_checkbox.setChecked(bool(data.get("autojoin_enabled", False)))
        self.antiout_checkbox.setChecked(bool(data.get("antiout_enabled", False)))
        self.raw_editor.setPlainText(raw_text)
        self.validation_label.setText("")

    def collect_form_data(self) -> dict[str, object]:
        return {
            "prefix": self.prefix_input.text().strip(),
            "admin_bot": [line.strip() for line in self.admin_ids_input.toPlainText().splitlines() if line.strip()],
            "gemini_api_keys": [line.strip() for line in self.api_keys_input.toPlainText().splitlines() if line.strip()],
            "welcome_enabled": self.welcome_checkbox.isChecked(),
            "autojoin_enabled": self.autojoin_checkbox.isChecked(),
            "antiout_enabled": self.antiout_checkbox.isChecked(),
        }

    def raw_text(self) -> str:
        return self.raw_editor.toPlainText()

    def show_validation(self, message: str, error: bool) -> None:
        color = "#dc2626" if error else "#0f766e"
        self.validation_label.setStyleSheet(f"color:{color}; font-weight:600;")
        self.validation_label.setText(vi(message))
