from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable, Sequence

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.account_service import SessionProfile
from core.localization import vi
from core.zca_manifest import ZcaMethodSpec


def format_payload(payload: object) -> str:
    if payload is None:
        return "Khong co du lieu tra ve."
    if isinstance(payload, str):
        return payload if payload.strip() else "Khong co du lieu tra ve."
    if isinstance(payload, (list, tuple, set)) and len(payload) == 0:
        return "Khong co du lieu tra ve."
    if isinstance(payload, dict) and len(payload) == 0:
        return "Khong co du lieu tra ve."
    try:
        return json.dumps(payload, ensure_ascii=False, indent=2)
    except TypeError:
        return str(payload)


def format_json_value(payload: object) -> str:
    if payload is None:
        return "null"
    try:
        return json.dumps(payload, ensure_ascii=False, indent=2)
    except TypeError:
        return json.dumps(str(payload), ensure_ascii=False, indent=2)


def build_wrapped_button_widget(buttons: Sequence[QPushButton], *, columns: int = 4) -> QWidget:
    container = QWidget()
    grid = QGridLayout(container)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setHorizontalSpacing(10)
    grid.setVerticalSpacing(10)
    for index, button in enumerate(buttons):
        row = index // columns
        column = index % columns
        button.setMinimumHeight(36)
        grid.addWidget(button, row, column)
    grid.setColumnStretch(columns, 1)
    return container


def wrap_scroll_widget(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    area.setAlignment(Qt.AlignmentFlag.AlignTop)
    area.setWidget(widget)
    return area


def build_page_splitter(top_widget: QWidget, bottom_widget: QWidget, *, sizes: tuple[int, int] = (520, 420)) -> QScrollArea:
    del sizes
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(14)
    layout.addWidget(top_widget)
    layout.addWidget(bottom_widget)
    layout.addStretch(1)
    return wrap_scroll_widget(container)


def _normalize_header_key(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    ascii_value = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
    return (
        ascii_value.lower()
        .replace(" ", "")
        .replace("đ", "d")
        .replace("Đ", "d")
        .replace("/", "")
        .replace("-", "")
        .replace("_", "")
    )


def _first_present(row_data: dict[str, Any], keys: Sequence[str]) -> Any:
    for key in keys:
        value = row_data.get(key)
        if value not in (None, ""):
            return value
    return ""


def _format_gender(value: Any) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, bool):
        return ""
    if isinstance(value, (int, float)):
        if int(value) == 0:
            return "Nam"
        if int(value) == 1:
            return "Nữ"
        return str(value)
    text = str(value).strip()
    normalized = _normalize_header_key(text)
    if normalized in {"0", "male", "nam", "man", "m"}:
        return "Nam"
    if normalized in {"1", "female", "nu", "nữ", "woman", "f"}:
        return "Nữ"
    return text


def _phone_from_row(row_data: dict[str, Any]) -> str:
    direct_value = _first_present(
        row_data,
        [
            "phone",
            "phoneNumber",
            "phone_number",
            "mobile",
            "mobileNumber",
            "mobile_number",
            "sdt",
            "soDienThoai",
            "contactPhone",
            "contact_phone",
        ],
    )
    if direct_value not in (None, ""):
        return str(direct_value)

    for key in ("description", "status", "message", "content", "text"):
        value = row_data.get(key)
        if not isinstance(value, str):
            continue
        match = re.search(r"(?<!\d)(?:\+?84|0)\d{8,10}(?!\d)", value)
        if match:
            phone = match.group(0)
            if phone.startswith("84"):
                return "0" + phone[2:]
            if phone.startswith("+84"):
                return "0" + phone[3:]
            return phone
    return ""


def _member_count_from_row(row_data: dict[str, Any]) -> Any:
    value = _first_present(row_data, ["members", "memberCount", "totalMember", "totalMembers", "memCount"])
    if value not in (None, ""):
        return value
    for key in ("memberIds", "currentMems", "membersList", "participants"):
        members = row_data.get(key)
        if isinstance(members, (list, tuple, set)):
            return len(members)
    conversations = row_data.get("conversations")
    if isinstance(conversations, (list, tuple, set)):
        return len(conversations)
    return ""


class PhoneListDialog(QDialog):
    def __init__(self, file_path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.file_path = file_path
        self.setWindowTitle("Nhập danh sách số điện thoại")
        self.resize(560, 460)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        hint_label = QLabel("Nhập mỗi số điện thoại trên một dòng. Dữ liệu sẽ được lưu vào sdt.txt.")
        hint_label.setWordWrap(True)
        layout.addWidget(hint_label)

        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("0912345678\n0987654321")
        layout.addWidget(self.editor, 1)

        button_box = QDialogButtonBox()
        save_button = button_box.addButton("Lưu", QDialogButtonBox.ButtonRole.AcceptRole)
        cancel_button = button_box.addButton("Hủy", QDialogButtonBox.ButtonRole.RejectRole)
        save_button.clicked.connect(self.accept)
        cancel_button.clicked.connect(self.reject)
        layout.addWidget(button_box)

        if self.file_path.exists():
            self.editor.setPlainText(self.file_path.read_text(encoding="utf-8"))

    def save_to_file(self) -> list[str]:
        seen: set[str] = set()
        phone_numbers: list[str] = []
        for line in self.editor.toPlainText().splitlines():
            number = line.strip()
            if not number or number in seen:
                continue
            seen.add(number)
            phone_numbers.append(number)
        content = "\n".join(phone_numbers)
        if content:
            content += "\n"
        self.file_path.write_text(content, encoding="utf-8")
        return phone_numbers


class ClassicWorkspacePage(QWidget):
    cache_requested = pyqtSignal(str, str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._profiles: list[SessionProfile] = []
        self._mode_definitions: dict[str, dict[str, Any]] = {}
        self._current_mode = ""
        self._checked_account_rows: set[int] = set()
        self._checked_lower_rows: set[int] = set()
        self.phone_file_path = Path.cwd() / "sdt.txt"
        self._base_lower_columns: list[str] = ["Chọn", "STT", "Trạng Thái"]

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(8)

        self.page_title_label = QLabel("Quản lý tài khoản")
        self.page_title_label.setObjectName("classicSectionTitle")
        root_layout.addWidget(self.page_title_label)

        self.toolbar = QWidget()
        self.toolbar.setObjectName("classicToolbar")
        toolbar_layout = QHBoxLayout(self.toolbar)
        toolbar_layout.setContentsMargins(8, 6, 8, 6)
        toolbar_layout.setSpacing(8)

        self.run_button = QPushButton("Chạy")
        self.run_button.setObjectName("runActionButton")
        self.config_button = QPushButton("Cấu hình")
        self.folder_combo = QComboBox()
        self.folder_combo.addItems(["Test", "Default"])
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["[Tất cả tình trạng]", "Live", "Offline"])
        self.refresh_button = QPushButton("↻")
        self.tools_button = QPushButton("▤")

        toolbar_layout.addWidget(self.run_button)
        toolbar_layout.addWidget(self.config_button)
        toolbar_layout.addWidget(QLabel("Thư mục:"))
        toolbar_layout.addWidget(self.folder_combo)
        toolbar_layout.addWidget(QLabel("Lọc:"))
        toolbar_layout.addWidget(self.filter_combo)
        toolbar_layout.addWidget(self.refresh_button)
        toolbar_layout.addWidget(self.tools_button)
        toolbar_layout.addStretch(1)
        root_layout.addWidget(self.toolbar)

        self.account_table = QTableWidget(0, 12)
        self.account_table.setObjectName("classicPrimaryTable")
        self.account_table.setHorizontalHeaderLabels(
            ["Chọn", "STT", "Avatar", "Phone", "Tên", "Ngày sinh", "Giới tính", "Friend", "Group", "Proxy", "Tình Trạng", "Trạng Thái"]
        )
        self.account_table.verticalHeader().setVisible(False)
        self.account_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.account_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.account_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.account_table.setAlternatingRowColors(False)
        self.account_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.account_table.setMinimumHeight(320)
        self.account_table.horizontalHeader().setDefaultSectionSize(88)
        self.account_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.account_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.account_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.account_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.account_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        root_layout.addWidget(self.account_table)

        self.selection_summary_label = QLabel("Bôi đen: 0  Đã chọn: 0  Tất cả: 0")
        self.selection_summary_label.setObjectName("classicSummary")
        root_layout.addWidget(self.selection_summary_label)

        self.lower_header = QWidget()
        lower_header_layout = QHBoxLayout(self.lower_header)
        lower_header_layout.setContentsMargins(0, 0, 0, 0)
        lower_header_layout.setSpacing(8)

        self.lower_title_label = QLabel("Danh sách")
        self.lower_title_label.setObjectName("classicSectionLabel")
        self.lower_secondary_title_label = QLabel("")
        self.lower_secondary_title_label.setObjectName("classicSectionLabel")
        self.lower_secondary_title_label.hide()
        self.inline_label = QLabel("")
        self.inline_combo = QComboBox()
        self.inline_combo.hide()
        self.inline_input = QLineEdit()
        self.inline_input.setMinimumWidth(180)
        self.inline_button = QPushButton("")
        self.inline_button.hide()
        self.search_label = QLabel("Tìm kiếm:")
        self.search_input = QLineEdit()
        self.search_input.setMaximumWidth(220)

        lower_header_layout.addWidget(self.lower_title_label)
        lower_header_layout.addWidget(self.lower_secondary_title_label)
        lower_header_layout.addStretch(1)
        lower_header_layout.addWidget(self.inline_label)
        lower_header_layout.addWidget(self.inline_combo)
        lower_header_layout.addWidget(self.inline_input)
        lower_header_layout.addWidget(self.inline_button)
        lower_header_layout.addWidget(self.search_label)
        lower_header_layout.addWidget(self.search_input)
        root_layout.addWidget(self.lower_header)

        self.lower_table = QTableWidget(0, 3)
        self.lower_table.setObjectName("classicSecondaryTable")
        self.lower_table.setHorizontalHeaderLabels(["Chọn", "STT", "Trạng Thái"])
        self.lower_table.verticalHeader().setVisible(False)
        self.lower_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.lower_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.lower_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.lower_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.lower_table.setMinimumHeight(300)
        self.lower_table.horizontalHeader().setStretchLastSection(True)
        root_layout.addWidget(self.lower_table, 1)

        self.lower_summary_label = QLabel("Bôi đen: 0  Đã chọn: 0  Tất cả: 0")
        self.lower_summary_label.setObjectName("classicSummary")
        root_layout.addWidget(self.lower_summary_label)

        self.status_label = QLabel("Sẵn sàng.")
        self.status_label.setObjectName("classicStatus")
        self.status_label.setWordWrap(True)
        root_layout.addWidget(self.status_label)

        self.account_table.itemSelectionChanged.connect(self._update_selection_summaries)
        self.account_table.cellClicked.connect(self._handle_account_cell_clicked)
        self.account_table.customContextMenuRequested.connect(self._show_account_context_menu)
        self.lower_table.itemSelectionChanged.connect(self._update_selection_summaries)
        self.lower_table.cellClicked.connect(self._handle_lower_cell_clicked)
        self.lower_table.customContextMenuRequested.connect(self._show_lower_context_menu)
        self.search_input.textChanged.connect(self._filter_lower_table)
        self.inline_button.clicked.connect(self._handle_inline_button_clicked)
        self.inline_combo.currentIndexChanged.connect(self._handle_inline_selection_changed)

    def set_mode_definitions(self, modes: dict[str, dict[str, Any]]) -> None:
        self._mode_definitions = modes

    def set_view_mode(self, mode: str) -> None:
        self._current_mode = mode
        config = self._mode_definitions.get(mode, {})
        self.page_title_label.setText(vi(str(config.get("page_title", "Quản lý tài khoản"))))
        self.lower_title_label.setText(vi(str(config.get("lower_title", "Danh sách"))))
        secondary_title = str(config.get("lower_secondary_title", "")).strip()
        self.lower_secondary_title_label.setVisible(bool(secondary_title))
        self.lower_secondary_title_label.setText(vi(secondary_title))

        inline_label = str(config.get("input_label", "")).strip()
        inline_button = str(config.get("input_button", "")).strip()
        use_phone_dialog = bool(config.get("use_phone_dialog", False))
        use_inline_combo = bool(config.get("use_inline_combo", False))
        self.inline_label.setVisible(bool(inline_label))
        self.inline_label.setText(vi(inline_label))
        self.inline_combo.setVisible(use_inline_combo)
        self.inline_input.setVisible(bool((inline_label or inline_button) and not use_phone_dialog and not use_inline_combo))
        self.inline_input.setPlaceholderText(vi(str(config.get("input_placeholder", ""))))
        self.inline_combo.blockSignals(True)
        self.inline_combo.clear()
        for option in config.get("inline_combo_options", []):
            if isinstance(option, dict):
                self.inline_combo.addItem(str(option.get("label", "")), option.get("value"))
            else:
                self.inline_combo.addItem(str(option), str(option))
        self.inline_combo.blockSignals(False)
        self.inline_button.setVisible(bool(inline_button))
        self.inline_button.setText(vi(inline_button))

        columns = list(config.get("lower_columns", ["Chọn", "STT", "Trạng Thái"]))
        self._base_lower_columns = [str(item) for item in columns]
        self._set_lower_columns(self._base_lower_columns)

        self._show_all_account_rows()
        if use_phone_dialog:
            self.load_phone_numbers_from_file()
        else:
            self.show_result(config.get("sample_rows", []), error=False)
        self.set_status(str(config.get("status", "Sẵn sàng.")), error=False)

    def load_profiles(self, profiles: Iterable[SessionProfile]) -> None:
        self._profiles = list(profiles)
        rows = self._profiles or [SessionProfile(name="Default", account_file="account.json")]
        self._checked_account_rows = {row for row in self._checked_account_rows if row < len(rows)}
        self.account_table.setRowCount(len(rows))
        for row_index, profile in enumerate(rows):
            values = [
                "☑" if row_index in self._checked_account_rows else "☐",
                str(row_index + 1),
                "👤",
                self._guess_phone(profile),
                profile.name,
                "-",
                "-",
                "0",
                "0",
                profile.proxy or "",
                "Live",
                "",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column in {0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11}:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if row_index == 0 and column != 0:
                    item.setBackground(QColor("#0078d7"))
                    item.setForeground(QColor("#ffffff"))
                elif row_index > 0:
                    item.setBackground(QColor("#d9f2bc"))
                self.account_table.setItem(row_index, column, item)
        if rows:
            self.account_table.selectRow(0)
        self._update_selection_summaries()

    def current_profile_name(self) -> str:
        row = self.account_table.currentRow()
        if 0 <= row < len(self._profiles):
            return self._profiles[row].name
        if self._profiles:
            return self._profiles[0].name
        return "Default"

    def set_status(self, text: str, *, error: bool = False) -> None:
        self.status_label.setStyleSheet(f"color:{'#b91c1c' if error else '#374151'};")
        self.status_label.setText(vi(text))

    def show_result(self, payload: object, *, error: bool = False) -> None:
        rows = self._rows_from_payload(payload)
        self._checked_lower_rows.clear()
        headers = [self.lower_table.horizontalHeaderItem(index).text() for index in range(self.lower_table.columnCount())]
        normalized_headers = [_normalize_header_key(header) for header in headers]
        self.lower_table.setRowCount(len(rows))
        for row_index, row_data in enumerate(rows):
            for column, header_key in enumerate(normalized_headers):
                value = self._value_for_header(row_data, header_key, row_index, column)
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row_data)
                if column in {0, 1}:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.lower_table.setItem(row_index, column, item)
        self._filter_lower_table(self.search_input.text())
        self.set_status("Thành công." if not error else "Thất bại.", error=error)

    def _guess_phone(self, profile: SessionProfile) -> str:
        digits = "".join(character for character in profile.account_file if character.isdigit())
        return digits[:10] if len(digits) >= 8 else "-"

    def load_phone_numbers_from_file(self) -> None:
        if self.phone_file_path.exists():
            phone_numbers = [
                line.strip()
                for line in self.phone_file_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        else:
            phone_numbers = []
        self.show_result([{"phone": phone, "status": "Chưa xử lý"} for phone in phone_numbers], error=False)

    def _handle_inline_button_clicked(self) -> None:
        config = self._mode_definitions.get(self._current_mode, {})
        if not bool(config.get("use_phone_dialog", False)):
            if bool(config.get("use_inline_combo", False)):
                selected_key = str(self.inline_combo.currentData() or "")
                dataset_map = config.get("inline_combo_rows", {})
                rows = dataset_map.get(selected_key, []) if isinstance(dataset_map, dict) else []
                self.show_result(rows, error=False)
                self.set_status(f"Đã tải hội thoại phân loại: {self.inline_combo.currentText()}.", error=False)
            return
        dialog = PhoneListDialog(self.phone_file_path, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        phone_numbers = dialog.save_to_file()
        self.load_phone_numbers_from_file()
        self.set_status(f"Đã lưu {len(phone_numbers)} số điện thoại vào sdt.txt.", error=False)

    def _handle_inline_selection_changed(self) -> None:
        config = self._mode_definitions.get(self._current_mode, {})
        if not bool(config.get("use_inline_combo", False)):
            return
        placeholder = str(config.get("inline_combo_placeholder", "")).strip()
        current_value = str(self.inline_combo.currentData() or "")
        if placeholder and current_value == "":
            self.show_result([], error=False)

    def _selected_account_rows(self) -> list[int]:
        selection_model = self.account_table.selectionModel()
        if selection_model is None:
            return []
        return sorted({index.row() for index in selection_model.selectedRows()})

    def _selected_lower_rows(self) -> list[int]:
        selection_model = self.lower_table.selectionModel()
        if selection_model is None:
            return []
        return sorted({index.row() for index in selection_model.selectedRows()})

    def _handle_account_cell_clicked(self, row: int, column: int) -> None:
        if column != 0:
            return
        self._toggle_account_rows([row], row not in self._checked_account_rows)

    def _handle_lower_cell_clicked(self, row: int, column: int) -> None:
        if column != 0:
            return
        self._toggle_lower_rows([row], row not in self._checked_lower_rows)

    def _toggle_account_rows(self, rows: list[int], checked: bool) -> None:
        for row in rows:
            if row < 0 or row >= self.account_table.rowCount():
                continue
            if checked:
                self._checked_account_rows.add(row)
            else:
                self._checked_account_rows.discard(row)
            item = self.account_table.item(row, 0)
            if item is not None:
                item.setText("☑" if checked else "☐")
        self._update_selection_summaries()

    def _toggle_lower_rows(self, rows: list[int], checked: bool) -> None:
        for row in rows:
            if row < 0 or row >= self.lower_table.rowCount():
                continue
            if checked:
                self._checked_lower_rows.add(row)
            else:
                self._checked_lower_rows.discard(row)
            item = self.lower_table.item(row, 0)
            if item is not None:
                item.setText("☑" if checked else "☐")
        self._update_selection_summaries()

    def _hide_account_rows(self, *, hide_checked: bool) -> None:
        for row in range(self.account_table.rowCount()):
            should_hide = row in self._checked_account_rows if hide_checked else row not in self._checked_account_rows
            self.account_table.setRowHidden(row, should_hide)

    def _hide_lower_rows(self, *, hide_checked: bool) -> None:
        for row in range(self.lower_table.rowCount()):
            should_hide = row in self._checked_lower_rows if hide_checked else row not in self._checked_lower_rows
            self.lower_table.setRowHidden(row, should_hide)

    def _show_all_account_rows(self) -> None:
        for row in range(self.account_table.rowCount()):
            self.account_table.setRowHidden(row, False)

    def _show_all_lower_rows(self) -> None:
        for row in range(self.lower_table.rowCount()):
            self.lower_table.setRowHidden(row, False)

    def _load_mode_dataset(self, dataset_key: str) -> None:
        config = self._mode_definitions.get(self._current_mode, {})
        if dataset_key == "cached_rows":
            cached_method = str(config.get("cached_method") or config.get("fresh_method") or "").strip()
            if cached_method:
                self.cache_requested.emit(self.current_profile_name(), cached_method, {})
                self.set_status(f"Đang lấy dữ liệu cũ từ cache {cached_method}...", error=False)
                return
        if dataset_key == "fresh_rows":
            live_method = str(config.get("fresh_method", "")).strip()
            if live_method:
                signal = getattr(self, "execute_requested", None)
                if signal is not None and hasattr(signal, "emit"):
                    signal.emit(self.current_profile_name(), live_method, list(config.get("fresh_args", [])))
                    self.set_status(f"Đang quét dữ liệu mới bằng {live_method}...", error=False)
                    return
        dataset = config.get(dataset_key, [])
        if isinstance(dataset, list):
            self._set_lower_columns(self._base_lower_columns)
            self.show_result(dataset, error=False)
        label = "dữ liệu cũ" if dataset_key == "cached_rows" else "dữ liệu mới"
        self.set_status(f"Đã tải {label}.", error=False)

    def _show_account_context_menu(self, position) -> None:
        row = self.account_table.rowAt(position.y())
        if row >= 0 and row not in self._selected_account_rows():
            self.account_table.selectRow(row)

        selected_rows = self._selected_account_rows()
        menu = QMenu(self)

        choose_selected_action = menu.addAction("Chọn bôi đen")
        choose_all_action = menu.addAction("Chọn tất cả")
        clear_all_action = menu.addAction("Bỏ chọn tất cả")
        menu.addSeparator()
        hide_checked_action = menu.addAction("Ẩn dòng tích chọn")
        hide_unchecked_action = menu.addAction("Ẩn dòng không tích")
        show_all_action = menu.addAction("Hiện tất cả dòng")
        menu.addSeparator()

        config = self._mode_definitions.get(self._current_mode, {})
        loader_menu = None
        cached_action = None
        fresh_action = None
        classified_action = None
        loader_label = str(config.get("account_context_loader_label", "")).strip()
        if loader_label:
            if config.get("account_context_loader_direct", False):
                classified_action = menu.addAction(loader_label)
            else:
                loader_menu = menu.addMenu(loader_label)
                cached_action = loader_menu.addAction("Lấy từ dữ liệu cũ")
                fresh_action = loader_menu.addAction("Quét dữ liệu mới")

        reload_action = menu.addAction("Tải lại danh sách")

        action = menu.exec(self.account_table.viewport().mapToGlobal(position))
        if action is None:
            return
        if action == choose_selected_action:
            target_rows = selected_rows or ([row] if row >= 0 else [])
            self._toggle_account_rows(target_rows, True)
            return
        if action == choose_all_action:
            self._toggle_account_rows(list(range(self.account_table.rowCount())), True)
            return
        if action == clear_all_action:
            self._toggle_account_rows(list(self._checked_account_rows), False)
            return
        if action == hide_checked_action:
            self._hide_account_rows(hide_checked=True)
            return
        if action == hide_unchecked_action:
            self._hide_account_rows(hide_checked=False)
            return
        if action == show_all_action:
            self._show_all_account_rows()
            return
        if classified_action is not None and action == classified_action:
            live_method = str(config.get("fresh_method", "")).strip()
            if live_method:
                signal = getattr(self, "execute_requested", None)
                if signal is not None and hasattr(signal, "emit"):
                    signal.emit(self.current_profile_name(), live_method, list(config.get("fresh_args", [])))
                    self.set_status(f"Đang tải {loader_label} bằng {live_method}...", error=False)
                    return
            options = config.get("inline_combo_options", [])
            if options:
                self.inline_combo.setCurrentIndex(0)
            rows = config.get("fresh_rows", [])
            if isinstance(rows, list):
                self.show_result(rows, error=False)
            self.set_status(f"Đã tải {loader_label}.", error=False)
            return
        if cached_action is not None and action == cached_action:
            self._load_mode_dataset("cached_rows")
            return
        if fresh_action is not None and action == fresh_action:
            self._load_mode_dataset("fresh_rows")
            return
        if action == reload_action:
            self._show_all_account_rows()
            self.load_profiles(self._profiles)
            self.set_status("Đã tải lại danh sách tài khoản.", error=False)
            return

    def _show_lower_context_menu(self, position) -> None:
        config = self._mode_definitions.get(self._current_mode, {})
        loader_label = str(config.get("lower_context_loader_label", "")).strip()
        row = self.lower_table.rowAt(position.y())
        if row >= 0 and row not in self._selected_lower_rows():
            self.lower_table.selectRow(row)

        selected_rows = self._selected_lower_rows()
        menu = QMenu(self)
        choose_selected_action = menu.addAction("Chọn bôi đen")
        choose_all_action = menu.addAction("Chọn tất cả")
        clear_all_action = menu.addAction("Bỏ chọn tất cả")
        menu.addSeparator()
        hide_checked_action = menu.addAction("Ẩn dòng tích chọn")
        hide_unchecked_action = menu.addAction("Ẩn dòng không tích")
        show_all_action = menu.addAction("Hiện tất cả dòng")
        load_action = None
        if loader_label and row >= 0:
            menu.addSeparator()
            load_action = menu.addAction(loader_label)

        action = menu.exec(self.lower_table.viewport().mapToGlobal(position))
        if action is None:
            return
        if action == choose_selected_action:
            target_rows = selected_rows or ([row] if row >= 0 else [])
            self._toggle_lower_rows(target_rows, True)
            return
        if action == choose_all_action:
            self._toggle_lower_rows(list(range(self.lower_table.rowCount())), True)
            return
        if action == clear_all_action:
            self._toggle_lower_rows(list(self._checked_lower_rows), False)
            return
        if action == hide_checked_action:
            self._hide_lower_rows(hide_checked=True)
            return
        if action == hide_unchecked_action:
            self._hide_lower_rows(hide_checked=False)
            return
        if action == show_all_action:
            self._show_all_lower_rows()
            return
        if load_action is None or action != load_action or row < 0:
            return

        item = self.lower_table.item(row, 0)
        row_data = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        if not isinstance(row_data, dict):
            return

        mapping_key = str(config.get("lower_context_mapping_key", "name"))
        mapping_value = str(row_data.get(mapping_key) or "")
        data_map = config.get("lower_context_rows", {})
        member_rows = data_map.get(mapping_value, []) if isinstance(data_map, dict) else []
        if isinstance(member_rows, list):
            lower_context_columns = config.get("lower_context_columns", [])
            if isinstance(lower_context_columns, list) and lower_context_columns:
                self._set_lower_columns([str(item) for item in lower_context_columns])
            self.show_result(member_rows, error=False)
            self.set_status(f"Đã tải thành viên nhóm: {mapping_value}.", error=False)

    def _set_lower_columns(self, columns: list[str]) -> None:
        self.lower_table.setColumnCount(len(columns))
        self.lower_table.setHorizontalHeaderLabels([vi(str(item)) for item in columns])
        header = self.lower_table.horizontalHeader()
        for index in range(len(columns)):
            mode_resize = QHeaderView.ResizeMode.Stretch if 0 < index < len(columns) - 1 else QHeaderView.ResizeMode.ResizeToContents
            header.setSectionResizeMode(index, mode_resize)

    def _rows_from_payload(self, payload: object) -> list[dict[str, Any]]:
        if isinstance(payload, list):
            return [item for item in payload if isinstance(item, dict)] or [{"text": str(item)} for item in payload]
        if isinstance(payload, dict):
            for key in ["gridInfoMap", "groupInfoMap", "groupInfos"]:
                group_map = payload.get(key)
                if isinstance(group_map, dict):
                    return [value for value in group_map.values() if isinstance(value, dict)]
            grid_map = payload.get("gridVerMap")
            if isinstance(grid_map, dict):
                return [
                    {"groupId": str(group_id), "name": str(group_id), "status": "Live"}
                    for group_id in grid_map.keys()
                ]
            for key in ["result", "data", "users", "friends", "groups", "items", "rows", "labelData", "labels", "conversations", "members"]:
                nested = payload.get(key)
                if isinstance(nested, list):
                    return [item for item in nested if isinstance(item, dict)] or [{"text": str(item)} for item in nested]
                if isinstance(nested, dict):
                    nested_rows = self._rows_from_payload(nested)
                    if nested_rows:
                        return nested_rows
            if payload and all(isinstance(value, dict) for value in payload.values()):
                return [value for value in payload.values() if isinstance(value, dict)]
            return [payload]
        if payload in (None, ""):
            return []
        return [{"text": str(payload)}]

    def _value_for_header(self, row_data: dict[str, Any], header_key: str, row_index: int, column: int) -> str:
        if header_key == "chon":
            return "☑" if row_index in self._checked_lower_rows else "☐"
        if header_key == "stt":
            return str(row_index + 1)

        value_map = {
            "avatar": row_data.get("avatar") or row_data.get("avt") or row_data.get("fullAvt") or "👤",
            "phone": _phone_from_row(row_data),
            "sodienthoai": _phone_from_row(row_data),
            "ten": row_data.get("name") or row_data.get("displayName") or row_data.get("zaloName") or row_data.get("username") or row_data.get("title") or "",
            "tennhom": row_data.get("name") or row_data.get("groupName") or row_data.get("title") or row_data.get("groupId") or "",
            "members": _member_count_from_row(row_data),
            "link": row_data.get("link") or row_data.get("url") or "",
            "linknhom": row_data.get("link") or row_data.get("url") or row_data.get("text") or "",
            "vaitro": row_data.get("role") or row_data.get("vaiTro") or "",
            "khoanhantin": row_data.get("mute") or "",
            "taikhoan": row_data.get("account") or row_data.get("userId") or row_data.get("uid") or "",
            "trangthai": row_data.get("status") or row_data.get("message") or row_data.get("text") or "",
            "loai": row_data.get("type") or row_data.get("label") or row_data.get("text") or row_data.get("textKey") or "",
            "gioitinh": _format_gender(row_data.get("gender")),
            "ngaysinh": row_data.get("birthday") or row_data.get("sdob") or row_data.get("dob") or "",
            "thoigian": row_data.get("time") or row_data.get("createdAt") or row_data.get("createdTime") or "",
            "noidung": row_data.get("content") or row_data.get("message") or "",
            "idnhom": row_data.get("groupId") or "",
            "id": row_data.get("id") or row_data.get("userId") or row_data.get("uid") or row_data.get("groupId") or "",
        }
        if header_key in value_map:
            return str(value_map[header_key] or "")
        return str(row_data.get(header_key) or row_data.get("text") or "")

    def _update_selection_summaries(self) -> None:
        top_selected = len(self._selected_account_rows())
        lower_selected = len(self.lower_table.selectionModel().selectedRows()) if self.lower_table.selectionModel() else 0
        self.selection_summary_label.setText(vi(f"Bôi đen: {top_selected}  Đã chọn: {len(self._checked_account_rows)}  Tất cả: {self.account_table.rowCount()}"))
        self.lower_summary_label.setText(vi(f"Bôi đen: {lower_selected}  Đã chọn: {len(self._checked_lower_rows)}  Tất cả: {self.lower_table.rowCount()}"))

    def _filter_lower_table(self, text: str) -> None:
        keyword = text.strip().lower()
        for row in range(self.lower_table.rowCount()):
            visible = True
            if keyword:
                haystack = " ".join(
                    self.lower_table.item(row, column).text().lower()
                    for column in range(self.lower_table.columnCount())
                    if self.lower_table.item(row, column) is not None
                )
                visible = keyword in haystack
            self.lower_table.setRowHidden(row, not visible)


class MethodCatalogWidget(QWidget):
    run_requested = pyqtSignal(str, object)

    def __init__(
        self,
        specs: Sequence[ZcaMethodSpec] | None = None,
        *,
        title: str = "Danh sach API",
        show_category_filter: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._all_specs: list[ZcaMethodSpec] = list(specs or [])
        self._filtered_specs: list[ZcaMethodSpec] = []
        self._show_category_filter = show_category_filter

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("font-size:16px; font-weight:700;")
        layout.addWidget(self.title_label)

        filter_grid = QGridLayout()
        filter_grid.setHorizontalSpacing(10)
        filter_grid.setVerticalSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tim theo method, mo ta...")
        self.search_input.textChanged.connect(self._render_specs)
        self.category_combo = QComboBox()
        self.category_combo.currentIndexChanged.connect(self._render_specs)
        filter_grid.addWidget(QLabel("Tim kiem"), 0, 0)
        filter_grid.addWidget(self.search_input, 0, 1)
        filter_grid.addWidget(QLabel("Category"), 0, 2)
        filter_grid.addWidget(self.category_combo, 0, 3)
        layout.addLayout(filter_grid)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Method", "Category", "Tom tat", "Docs"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setMinimumHeight(180)
        self.table.itemSelectionChanged.connect(self._sync_selected_spec)
        layout.addWidget(self.table, 1)

        self.docs_browser = QTextBrowser()
        self.docs_browser.setOpenExternalLinks(True)
        self.docs_browser.setMaximumHeight(110)
        self.docs_browser.setMinimumHeight(86)
        layout.addWidget(self.docs_browser)

        args_row = QHBoxLayout()
        args_row.addWidget(QLabel("Args JSON"))
        self.reset_args_button = QPushButton("Reset args")
        self.reset_args_button.clicked.connect(self._reset_args_for_selected)
        args_row.addStretch(1)
        args_row.addWidget(self.reset_args_button)
        layout.addLayout(args_row)

        self.args_editor = QPlainTextEdit()
        self.args_editor.setPlaceholderText('["THREAD_ID", "$ThreadType.Group"]')
        self.args_editor.setMinimumHeight(120)
        layout.addWidget(self.args_editor)

        button_row = QHBoxLayout()
        self.run_button = QPushButton("Chay API")
        self.run_button.clicked.connect(self._emit_run_requested)
        self.clear_result_button = QPushButton("Xoa ket qua")
        self.clear_result_button.clicked.connect(lambda: self.result_view.clear())
        button_row.addWidget(self.run_button)
        button_row.addWidget(self.clear_result_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.result_view = QPlainTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setMinimumHeight(180)
        layout.addWidget(self.result_view)

        self.set_specs(self._all_specs)

    def set_specs(self, specs: Sequence[ZcaMethodSpec]) -> None:
        self._all_specs = list(specs)
        categories = sorted({spec.category for spec in self._all_specs})
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("Tat ca", "all")
        for category in categories:
            self.category_combo.addItem(category, category)
        self.category_combo.blockSignals(False)
        should_show_category = self._show_category_filter and len(categories) > 1
        self.category_combo.setVisible(should_show_category)
        self._render_specs()

    def set_result(self, payload: object, *, error: bool = False) -> None:
        self.result_view.setStyleSheet("color:#dc2626;" if error else "")
        self.result_view.setPlainText(format_payload(payload))

    def _render_specs(self) -> None:
        keyword = self.search_input.text().strip().lower()
        category = str(self.category_combo.currentData() or "all")
        self._filtered_specs = []
        for spec in self._all_specs:
            haystack = " ".join([spec.name, spec.category, spec.summary]).lower()
            if keyword and keyword not in haystack:
                continue
            if category != "all" and spec.category != category:
                continue
            self._filtered_specs.append(spec)

        self.table.setRowCount(len(self._filtered_specs))
        for row_index, spec in enumerate(self._filtered_specs):
            values = [spec.name, vi(spec.category), vi(spec.summary), spec.docs_url]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 3:
                    item.setToolTip(spec.docs_url)
                self.table.setItem(row_index, column, item)

        if self._filtered_specs:
            self.table.selectRow(0)
            self._sync_selected_spec()
        else:
            self.docs_browser.setHtml("<i>Khong co phuong thuc phu hop.</i>")

    def _current_spec(self) -> ZcaMethodSpec | None:
        current_row = self.table.currentRow()
        if current_row < 0 or current_row >= len(self._filtered_specs):
            return None
        return self._filtered_specs[current_row]

    def _sync_selected_spec(self) -> None:
        spec = self._current_spec()
        if spec is None:
            return
        self.docs_browser.setHtml(
            f"<b>{spec.name}</b><br>{vi(spec.summary)}<br><a href=\"{spec.docs_url}\">{spec.docs_url}</a>"
        )
        self._reset_args_for_selected()

    def _reset_args_for_selected(self) -> None:
        spec = self._current_spec()
        if spec is None:
            return
        self.args_editor.setPlainText(format_json_value(spec.default_args))

    def _emit_run_requested(self) -> None:
        spec = self._current_spec()
        if spec is None:
            self.set_result("Hay chon mot method.", error=True)
            return
        text = self.args_editor.toPlainText().strip()
        try:
            parsed = json.loads(text or "[]")
        except json.JSONDecodeError as error:
            self.set_result(vi(f"JSON loi dong {error.lineno}, cot {error.colno}: {error.msg}"), error=True)
            return
        if not isinstance(parsed, list):
            self.set_result(vi("Args JSON phai la array."), error=True)
            return
        self.run_requested.emit(spec.name, parsed)
