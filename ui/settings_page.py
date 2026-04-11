from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.settings_service import AppSettings, SeedingScenarioSettings
from core.localization import vi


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
        self.data_dir_input = QLineEdit()
        self.log_dir_input = QLineEdit()
        self.auto_restart_checkbox = QCheckBox("Bat auto restart")
        self.max_log_lines_input = QSpinBox()
        self.max_log_lines_input.setRange(200, 10000)
        self.dark_theme_checkbox = QCheckBox("Bat dark theme")
        self.max_workers_input = QSpinBox()
        self.max_workers_input.setRange(1, 32)
        self.request_timeout_input = QSpinBox()
        self.request_timeout_input.setRange(10, 1800)
        self.batch_confirm_threshold_input = QSpinBox()
        self.batch_confirm_threshold_input.setRange(1, 1000)
        self.session_operation_limit_input = QSpinBox()
        self.session_operation_limit_input.setRange(1, 50000)
        self.dry_run_checkbox = QCheckBox("Bat dry-run cho tac vu hang loat")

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
        form.addRow("Thu muc du lieu", self.data_dir_input)
        form.addRow("Thu muc log", self.log_dir_input)
        form.addRow("So dong log toi da", self.max_log_lines_input)
        form.addRow("So worker toi da", self.max_workers_input)
        form.addRow("Timeout request (s)", self.request_timeout_input)
        form.addRow("Nguong xac nhan batch", self.batch_confirm_threshold_input)
        form.addRow("Quota toi da moi phien", self.session_operation_limit_input)
        layout.addLayout(form)
        layout.addWidget(self.auto_restart_checkbox)
        layout.addWidget(self.dark_theme_checkbox)
        layout.addWidget(self.dry_run_checkbox)

        scenario_box = QGroupBox("Kich ban mau: Seeding nhom test")
        scenario_layout = QFormLayout(scenario_box)
        scenario_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.scenario_enabled_checkbox = QCheckBox("Bat kich ban mau")
        self.detect_links_checkbox = QCheckBox("Phat hien link nhom Zalo trong tin nhan")
        self.join_groups_checkbox = QCheckBox("Tham gia vao nhom tu link phat hien")
        self.send_welcome_checkbox = QCheckBox("Gui tin nhan chao tu file noidung.txt")
        self.log_join_checkbox = QCheckBox("Luu log tat ca hoat dong join")
        self.scenario_message_template_input = QLineEdit()
        self.scenario_queue_file_input = QLineEdit()
        self.scenario_joined_file_input = QLineEdit()
        self.scenario_session_limit_input = QSpinBox()
        self.scenario_session_limit_input.setRange(1, 10000)
        self.scenario_summary_label = QLabel("")
        self.scenario_summary_label.setWordWrap(True)

        scenario_layout.addRow("Trang thai", self.scenario_enabled_checkbox)
        scenario_layout.addRow("Buoc 1", self.detect_links_checkbox)
        scenario_layout.addRow("Buoc 2", self.join_groups_checkbox)
        scenario_layout.addRow("Buoc 3", self.send_welcome_checkbox)
        scenario_layout.addRow("Buoc 4", self.log_join_checkbox)
        scenario_layout.addRow("File noi dung", self.scenario_message_template_input)
        scenario_layout.addRow("File queue link", self.scenario_queue_file_input)
        scenario_layout.addRow("File nhom da join", self.scenario_joined_file_input)
        scenario_layout.addRow("Gioi han moi phien", self.scenario_session_limit_input)
        scenario_layout.addRow("Tom tat", self.scenario_summary_label)
        layout.addWidget(scenario_box)

        for widget in [
            self.scenario_enabled_checkbox,
            self.detect_links_checkbox,
            self.join_groups_checkbox,
            self.send_welcome_checkbox,
            self.log_join_checkbox,
        ]:
            widget.stateChanged.connect(self._update_scenario_summary)
        for widget in [
            self.scenario_message_template_input,
            self.scenario_queue_file_input,
            self.scenario_joined_file_input,
        ]:
            widget.textChanged.connect(self._update_scenario_summary)
        self.scenario_session_limit_input.valueChanged.connect(self._update_scenario_summary)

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
        self.data_dir_input.setText(settings.data_dir)
        self.log_dir_input.setText(settings.log_dir)
        self.auto_restart_checkbox.setChecked(settings.auto_restart)
        self.max_log_lines_input.setValue(settings.max_log_lines)
        self.dark_theme_checkbox.setChecked(settings.dark_theme)
        self.max_workers_input.setValue(settings.max_workers)
        self.request_timeout_input.setValue(settings.request_timeout_seconds)
        self.batch_confirm_threshold_input.setValue(settings.batch_confirm_threshold)
        self.session_operation_limit_input.setValue(settings.session_operation_limit)
        self.dry_run_checkbox.setChecked(settings.dry_run)
        self.scenario_enabled_checkbox.setChecked(settings.seeding_group_test.enabled)
        self.detect_links_checkbox.setChecked(settings.seeding_group_test.detect_group_links)
        self.join_groups_checkbox.setChecked(settings.seeding_group_test.join_detected_groups)
        self.send_welcome_checkbox.setChecked(settings.seeding_group_test.send_welcome_message)
        self.log_join_checkbox.setChecked(settings.seeding_group_test.log_join_activity)
        self.scenario_message_template_input.setText(settings.seeding_group_test.message_template_file)
        self.scenario_queue_file_input.setText(settings.seeding_group_test.queue_file)
        self.scenario_joined_file_input.setText(settings.seeding_group_test.joined_file)
        self.scenario_session_limit_input.setValue(settings.seeding_group_test.session_link_limit)
        self._update_scenario_summary()
        self.message_label.setText("")

    def collect_settings(self) -> AppSettings:
        return AppSettings(
            project_dir=self.project_dir_input.text().strip(),
            node_executable=self.node_input.text().strip(),
            entry_file=self.entry_combo.currentText().strip(),
            data_dir=self.data_dir_input.text().strip(),
            log_dir=self.log_dir_input.text().strip(),
            auto_restart=self.auto_restart_checkbox.isChecked(),
            max_log_lines=int(self.max_log_lines_input.value()),
            dark_theme=self.dark_theme_checkbox.isChecked(),
            max_workers=int(self.max_workers_input.value()),
            request_timeout_seconds=int(self.request_timeout_input.value()),
            batch_confirm_threshold=int(self.batch_confirm_threshold_input.value()),
            session_operation_limit=int(self.session_operation_limit_input.value()),
            dry_run=self.dry_run_checkbox.isChecked(),
            seeding_group_test=SeedingScenarioSettings(
                enabled=self.scenario_enabled_checkbox.isChecked(),
                detect_group_links=self.detect_links_checkbox.isChecked(),
                join_detected_groups=self.join_groups_checkbox.isChecked(),
                send_welcome_message=self.send_welcome_checkbox.isChecked(),
                log_join_activity=self.log_join_checkbox.isChecked(),
                message_template_file=self.scenario_message_template_input.text().strip() or "noidung.txt",
                queue_file=self.scenario_queue_file_input.text().strip() or "linknhom.txt",
                joined_file=self.scenario_joined_file_input.text().strip() or "nhomdathamgia.txt",
                session_link_limit=int(self.scenario_session_limit_input.value()),
            ),
        )

    def set_message(self, text: str, error: bool = False) -> None:
        self.message_label.setStyleSheet(f"color:{'#dc2626' if error else '#0f766e'}; font-weight:600;")
        self.message_label.setText(vi(text))

    def _browse_project(self) -> None:
        path = QFileDialog.getExistingDirectory(self, vi("Chon thu muc project"), self.project_dir_input.text())
        if path:
            self.project_dir_input.setText(path)

    def _browse_node(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, vi("Chon Node executable"), self.node_input.text())
        if path:
            self.node_input.setText(path)

    def _update_scenario_summary(self) -> None:
        steps: list[str] = []
        if self.detect_links_checkbox.isChecked():
            steps.append("1. Phat hien link nhom Zalo trong tin nhan")
        if self.join_groups_checkbox.isChecked():
            steps.append("2. Tham gia vao nhom do")
        if self.send_welcome_checkbox.isChecked():
            steps.append(f"3. Gui tin nhan chao tu file {self.scenario_message_template_input.text().strip() or 'noidung.txt'}")
        if self.log_join_checkbox.isChecked():
            steps.append("4. Luu log tat ca hoat dong join")

        status = "Dang bat" if self.scenario_enabled_checkbox.isChecked() else "Dang tat"
        queue_file = self.scenario_queue_file_input.text().strip() or "linknhom.txt"
        joined_file = self.scenario_joined_file_input.text().strip() or "nhomdathamgia.txt"
        limit_text = str(self.scenario_session_limit_input.value())
        summary = [
            f"Trang thai: {status}",
            f"Gioi han moi phien: {limit_text} link",
            f"Queue file: {queue_file}",
            f"Nhom da join: {joined_file}",
            "Cac buoc kich ban:" if steps else "Chua chon buoc nao.",
            *steps,
        ]
        self.scenario_summary_label.setText(vi("\n".join(summary)))
