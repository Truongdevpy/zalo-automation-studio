from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
    QComboBox,
    QMenu,
    QPlainTextEdit,
)

from core.account_service import SessionProfile
from core.localization import vi
from ui.modules.common import format_payload


class AccountsPage(QWidget):
    save_profiles_requested = pyqtSignal()
    import_session_requested = pyqtSignal()
    export_session_requested = pyqtSignal()
    qr_login_requested = pyqtSignal(str)
    reload_profiles_requested = pyqtSignal()
    context_action_requested = pyqtSignal(str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.current_qr_path = ""
        self._checked_profile_names: set[str] = set()
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        splitter = QSplitter()
        splitter.addWidget(self._build_profile_panel())
        splitter.addWidget(self._build_action_panel())
        splitter.setSizes([520, 980])
        layout.addWidget(splitter, 1)

    def _build_profile_panel(self) -> QWidget:
        box = QGroupBox("Danh sach profile")
        layout = QVBoxLayout(box)
        layout.setSpacing(10)

        self.profile_table = QTableWidget(0, 5)
        self.profile_table.setHorizontalHeaderLabels(["Chon", "Ten", "Tep tai khoan", "Proxy", "QR login"])
        self.profile_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.profile_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.profile_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.profile_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.profile_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.profile_table.verticalHeader().setVisible(False)
        self.profile_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.profile_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.profile_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.profile_table.itemSelectionChanged.connect(self._sync_selected_profile)
        self.profile_table.itemChanged.connect(self._handle_profile_item_changed)
        self.profile_table.customContextMenuRequested.connect(self._show_profile_context_menu)
        layout.addWidget(self.profile_table, 1)

        self.selection_summary_label = QLabel("Boi den: 0 | Da chon: 0 | Tat ca: 0")
        layout.addWidget(self.selection_summary_label)

        button_row = QHBoxLayout()
        self.add_profile_button = QPushButton("Them")
        self.remove_profile_button = QPushButton("Xoa")
        self.save_profiles_button = QPushButton("Luu danh sach")
        self.import_button = QPushButton("Import session")
        self.export_button = QPushButton("Export session")
        self.add_profile_button.clicked.connect(self.add_profile_row)
        self.remove_profile_button.clicked.connect(self.remove_selected_profile)
        self.save_profiles_button.clicked.connect(self.save_profiles_requested.emit)
        self.import_button.clicked.connect(self.import_session_requested.emit)
        self.export_button.clicked.connect(self.export_session_requested.emit)
        for button in [
            self.add_profile_button,
            self.remove_profile_button,
            self.save_profiles_button,
            self.import_button,
            self.export_button,
        ]:
            button_row.addWidget(button)
        button_row.addStretch(1)
        layout.addLayout(button_row)
        return box

    def _build_action_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)

        quick_box = QGroupBox("Tac vu nhanh")
        quick_layout = QGridLayout(quick_box)
        quick_layout.setHorizontalSpacing(10)
        quick_layout.setVerticalSpacing(8)

        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(220)
        self.profile_combo.currentTextChanged.connect(self.select_profile)
        self.account_status_label = QLabel("Chua thuc thi lenh.")
        self.account_status_label.setWordWrap(True)
        self.qr_help_label = QLabel("Chi can bam Dang nhap QR. Quet xong he thong se tu luu session va nap thong tin tai khoan.")
        self.qr_help_label.setWordWrap(True)

        self.start_qr_login_button = QPushButton("Dang nhap QR")
        self.start_qr_login_button.clicked.connect(lambda: self.qr_login_requested.emit(self.current_profile_name()))

        quick_layout.addWidget(QLabel("Profile"), 0, 0)
        quick_layout.addWidget(self.profile_combo, 0, 1, 1, 3)
        quick_layout.addWidget(self.qr_help_label, 1, 0, 1, 4)
        quick_layout.addWidget(self.start_qr_login_button, 2, 0, 1, 2)
        quick_layout.addWidget(QLabel("Trang thai"), 3, 0)
        quick_layout.addWidget(self.account_status_label, 3, 1, 1, 3)
        layout.addWidget(quick_box)

        self.qr_box = QGroupBox("QR login")
        qr_layout = QVBoxLayout(self.qr_box)
        self.qr_image_label = QLabel("Chua co QR")
        self.qr_image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_image_label.setMinimumSize(280, 280)
        self.qr_image_label.setStyleSheet("border:1px dashed #94a3b8; border-radius:12px;")
        self.qr_path_label = QLabel("")
        self.qr_path_label.setWordWrap(True)
        self.qr_hint_label = QLabel("Nhan Dang nhap QR, sau do mo Zalo tren dien thoai de quet ma.")
        self.qr_hint_label.setWordWrap(True)
        qr_layout.addWidget(self.qr_image_label)
        qr_layout.addWidget(self.qr_hint_label)
        qr_layout.addWidget(self.qr_path_label)
        layout.addWidget(self.qr_box)
        self.qr_box.hide()

        result_box = QGroupBox("Ket qua / session output")
        result_layout = QVBoxLayout(result_box)
        self.result_view = QPlainTextEdit()
        self.result_view.setReadOnly(True)
        result_layout.addWidget(self.result_view)
        layout.addWidget(result_box, 1)
        return panel

    def load_profiles(self, profiles: Iterable[SessionProfile]) -> None:
        rows = list(profiles)
        previous_name = self.current_profile_name()
        available_names = {profile.name for profile in rows}
        self._checked_profile_names.intersection_update(available_names)
        self.profile_table.setRowCount(len(rows))
        self.profile_combo.clear()
        for row_index, profile in enumerate(rows):
            check_item = QTableWidgetItem()
            check_item.setFlags(
                Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable
            )
            check_item.setCheckState(
                Qt.CheckState.Checked if profile.name in self._checked_profile_names else Qt.CheckState.Unchecked
            )
            check_item.setData(Qt.ItemDataRole.UserRole, profile.name)
            self.profile_table.setItem(row_index, 0, check_item)

            values = [
                profile.name,
                profile.account_file,
                profile.proxy,
                "Co" if profile.login_qrcode else "Khong",
            ]
            for column, value in enumerate(values, start=1):
                self.profile_table.setItem(row_index, column, QTableWidgetItem(value))
            self.profile_table.setRowHidden(row_index, False)
            self.profile_combo.addItem(profile.name, profile.name)
        if self.profile_combo.count() == 0:
            self.profile_combo.addItem("Default", "Default")
        self.select_profile(previous_name)
        self._update_selection_summary()

    def collect_profiles(self) -> list[SessionProfile]:
        result: list[SessionProfile] = []
        for row in range(self.profile_table.rowCount()):
            name = self._table_text(row, 1) or f"Profile {row + 1}"
            account_file = self._table_text(row, 2) or "account.json"
            proxy = self._table_text(row, 3)
            qr_value = self._table_text(row, 4).lower()
            result.append(
                SessionProfile(
                    name=name,
                    account_file=account_file,
                    proxy=proxy,
                    login_qrcode=qr_value in {"co", "có", "true", "1", "yes", "y"},
                )
            )
        return result or [SessionProfile(name="Default", account_file="account.json")]

    def current_profile_name(self) -> str:
        return self.profile_combo.currentText().strip() or "Default"

    def selected_profile_name(self) -> str:
        row = self.profile_table.currentRow()
        if row < 0:
            return self.current_profile_name()
        return self._table_text(row, 1) or self.current_profile_name()

    def checked_profile_names(self) -> list[str]:
        return [self._table_text(row, 1) for row in range(self.profile_table.rowCount()) if self._table_text(row, 1) in self._checked_profile_names]

    def add_profile_row(self) -> None:
        row = self.profile_table.rowCount()
        self.profile_table.insertRow(row)
        profile_name = f"Profile {row + 1}"
        check_item = QTableWidgetItem()
        check_item.setFlags(
            Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable
        )
        check_item.setCheckState(Qt.CheckState.Unchecked)
        check_item.setData(Qt.ItemDataRole.UserRole, profile_name)
        self.profile_table.setItem(row, 0, check_item)
        defaults = [profile_name, f"sessions/{profile_name}/account.json", "", "Khong"]
        for column, value in enumerate(defaults, start=1):
            self.profile_table.setItem(row, column, QTableWidgetItem(value))
        self._update_selection_summary()

    def remove_selected_profile(self) -> None:
        row = self.profile_table.currentRow()
        if row >= 0:
            self._checked_profile_names.discard(self._table_text(row, 1))
            self.profile_table.removeRow(row)
            self._update_selection_summary()

    def choose_import_files(self) -> tuple[str, str]:
        account_path, _ = QFileDialog.getOpenFileName(self, "Chon account.json", "", "JSON files (*.json)")
        if not account_path:
            return "", ""
        cookie_path, _ = QFileDialog.getOpenFileName(self, "Chon cookie.json", "", "JSON files (*.json)")
        return account_path, cookie_path

    def choose_export_directory(self) -> str:
        return QFileDialog.getExistingDirectory(self, "Chon thu muc export session")

    def set_status(self, text: str, *, error: bool = False) -> None:
        self.account_status_label.setStyleSheet(f"color:{'#dc2626' if error else '#0f766e'}; font-weight:600;")
        self.account_status_label.setText(vi(text))

    def show_result(self, payload: object, *, error: bool = False) -> None:
        self.set_status(vi("Thanh cong." if not error else "That bai."), error=error)
        self.result_view.setPlainText(format_payload(payload))

    def set_qr_image(self, qr_path: str) -> None:
        self.current_qr_path = qr_path
        self.qr_box.show()
        self.qr_path_label.setText(qr_path)
        pixmap = QPixmap(qr_path)
        if pixmap.isNull():
            self.qr_image_label.setText(vi("Khong doc duoc QR"))
            return
        scaled = pixmap.scaled(280, 280, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.qr_image_label.setPixmap(scaled)
        self.qr_image_label.setText("")

    def clear_qr_image(self) -> None:
        self.current_qr_path = ""
        self.qr_image_label.setPixmap(QPixmap())
        self.qr_image_label.setText(vi("Chua co QR"))
        self.qr_path_label.setText("")
        self.qr_box.hide()

    def set_qr_running(self, running: bool) -> None:
        self.start_qr_login_button.setEnabled(not running)
        self.start_qr_login_button.setText(vi("Dang cho quet QR...") if running else vi("Dang nhap QR"))
        if running and not self.current_qr_path:
            self.qr_box.show()
            self.qr_image_label.setPixmap(QPixmap())
            self.qr_image_label.setText(vi("Dang tao QR..."))
            self.qr_path_label.setText("")
        elif not running and not self.current_qr_path:
            self.qr_box.hide()

    def _table_text(self, row: int, column: int) -> str:
        item = self.profile_table.item(row, column)
        return item.text().strip() if item else ""

    def select_profile(self, profile_name: str) -> None:
        if not profile_name:
            return
        index = self.profile_combo.findText(profile_name)
        if index >= 0:
            self.profile_combo.setCurrentIndex(index)
        for row in range(self.profile_table.rowCount()):
            if self._table_text(row, 1) == profile_name:
                self.profile_table.selectRow(row)
                break

    def _sync_selected_profile(self) -> None:
        profile_name = self.selected_profile_name()
        if not profile_name:
            return
        index = self.profile_combo.findText(profile_name)
        if index >= 0 and self.profile_combo.currentIndex() != index:
            self.profile_combo.blockSignals(True)
            self.profile_combo.setCurrentIndex(index)
            self.profile_combo.blockSignals(False)
        self._update_selection_summary()

    def _selected_rows(self) -> list[int]:
        selection_model = self.profile_table.selectionModel()
        if selection_model is None:
            return []
        return sorted({index.row() for index in selection_model.selectedRows()})

    def _update_selection_summary(self) -> None:
        highlighted = len(self._selected_rows())
        checked = len(self._checked_profile_names)
        total = self.profile_table.rowCount()
        self.selection_summary_label.setText(vi(f"Boi den: {highlighted} | Da chon: {checked} | Tat ca: {total}"))

    def _set_rows_checked(self, rows: list[int], checked: bool) -> None:
        self.profile_table.blockSignals(True)
        for row in rows:
            if not (0 <= row < self.profile_table.rowCount()):
                continue
            profile_name = self._table_text(row, 1)
            if not profile_name:
                continue
            item = self.profile_table.item(row, 0)
            if item is not None:
                item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
            if checked:
                self._checked_profile_names.add(profile_name)
            else:
                self._checked_profile_names.discard(profile_name)
        self.profile_table.blockSignals(False)
        self._update_selection_summary()

    def _context_target_profile_names(self, current_row: int) -> list[str]:
        if self._checked_profile_names:
            return list(self.checked_profile_names())
        selected_rows = self._selected_rows()
        if selected_rows:
            return [self._table_text(row, 1) for row in selected_rows if self._table_text(row, 1)]
        if current_row >= 0:
            name = self._table_text(current_row, 1)
            if name:
                return [name]
        current_name = self.current_profile_name()
        return [current_name] if current_name else []

    def _set_hidden_by_checked_state(self, *, hide_checked: bool) -> None:
        for row in range(self.profile_table.rowCount()):
            profile_name = self._table_text(row, 1)
            checked = profile_name in self._checked_profile_names
            self.profile_table.setRowHidden(row, checked if hide_checked else not checked)

    def _show_all_rows(self) -> None:
        for row in range(self.profile_table.rowCount()):
            self.profile_table.setRowHidden(row, False)

    def _handle_profile_item_changed(self, item: QTableWidgetItem) -> None:
        if item.column() != 0:
            return
        profile_name = str(item.data(Qt.ItemDataRole.UserRole) or self._table_text(item.row(), 1)).strip()
        if not profile_name:
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._checked_profile_names.add(profile_name)
        else:
            self._checked_profile_names.discard(profile_name)
        self._update_selection_summary()

    def _show_profile_context_menu(self, position) -> None:
        menu = QMenu(self)
        current_row = self.profile_table.rowAt(position.y())
        selected_rows = self._selected_rows()
        has_rows = self.profile_table.rowCount() > 0
        target_profiles = self._context_target_profile_names(current_row)

        choose_menu = menu.addMenu(vi("Chon"))
        choose_current = choose_menu.addAction(vi("Dong hien tai"))
        choose_highlighted = choose_menu.addAction(vi("Dong boi den"))
        choose_all = choose_menu.addAction(vi("Tat ca"))
        unchoose_all = menu.addAction(vi("Bo chon tat ca"))
        menu.addSeparator()
        hide_checked = menu.addAction(vi("An dong tich chon"))
        hide_unchecked = menu.addAction(vi("An dong khong tich"))
        show_all_rows = menu.addAction(vi("Hien tat ca dong"))
        menu.addSeparator()

        load_groups_menu = menu.addMenu(vi("Load danh sach nhom"))
        load_groups_cached = load_groups_menu.addAction(vi("Lay tu du lieu cu"))
        load_groups_live = load_groups_menu.addAction(vi("Quet du lieu moi"))

        load_friends_menu = menu.addMenu(vi("Load danh sach ban be"))
        load_friends_cached = load_friends_menu.addAction(vi("Lay tu du lieu cu"))
        load_friends_live = load_friends_menu.addAction(vi("Quet du lieu moi"))

        account_api_menu = menu.addMenu(vi("API tai khoan"))
        fetch_account_info = account_api_menu.addAction(vi("Thong tin tai khoan"))
        get_own_id = account_api_menu.addAction(vi("Lay Own ID"))
        get_cookie = account_api_menu.addAction(vi("Lay Cookie"))
        get_aliases = account_api_menu.addAction(vi("Danh sach alias"))

        menu.addSeparator()
        reload_profiles = menu.addAction(vi("Tai lai danh sach"))

        choose_current.setEnabled(current_row >= 0)
        choose_highlighted.setEnabled(bool(selected_rows))
        choose_all.setEnabled(has_rows)
        unchoose_all.setEnabled(bool(self._checked_profile_names))
        hide_checked.setEnabled(bool(self._checked_profile_names))
        hide_unchecked.setEnabled(has_rows)
        show_all_rows.setEnabled(has_rows)
        load_groups_menu.setEnabled(bool(target_profiles))
        load_friends_menu.setEnabled(bool(target_profiles))
        account_api_menu.setEnabled(bool(target_profiles))
        reload_profiles.setEnabled(True)

        chosen = menu.exec(self.profile_table.viewport().mapToGlobal(position))
        if chosen is None:
            return
        if chosen == choose_current and current_row >= 0:
            self._set_rows_checked([current_row], True)
        elif chosen == choose_highlighted and selected_rows:
            self._set_rows_checked(selected_rows, True)
        elif chosen == choose_all and has_rows:
            self._set_rows_checked(list(range(self.profile_table.rowCount())), True)
        elif chosen == unchoose_all:
            self._set_rows_checked(list(range(self.profile_table.rowCount())), False)
        elif chosen == hide_checked:
            self._set_hidden_by_checked_state(hide_checked=True)
        elif chosen == hide_unchecked:
            self._set_hidden_by_checked_state(hide_checked=False)
        elif chosen == show_all_rows:
            self._show_all_rows()
        elif chosen == load_groups_cached:
            self.context_action_requested.emit("load_groups_cached", {"profile_names": target_profiles})
        elif chosen == load_groups_live:
            self.context_action_requested.emit("load_groups_live", {"profile_names": target_profiles})
        elif chosen == load_friends_cached:
            self.context_action_requested.emit("load_friends_cached", {"profile_names": target_profiles})
        elif chosen == load_friends_live:
            self.context_action_requested.emit("load_friends_live", {"profile_names": target_profiles})
        elif chosen == fetch_account_info:
            self.context_action_requested.emit("fetch_account_info", {"profile_names": target_profiles})
        elif chosen == get_own_id:
            self.context_action_requested.emit("get_own_id", {"profile_names": target_profiles})
        elif chosen == get_cookie:
            self.context_action_requested.emit("get_cookie", {"profile_names": target_profiles})
        elif chosen == get_aliases:
            self.context_action_requested.emit("get_alias_list", {"profile_names": target_profiles})
        elif chosen == reload_profiles:
            self.reload_profiles_requested.emit()
