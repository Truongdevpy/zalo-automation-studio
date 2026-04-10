from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QMenu,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.group_service import GroupTarget, LinkRecord
from core.localization import vi


class GroupToolsPage(QWidget):
    refresh_requested = pyqtSignal()
    join_selected_requested = pyqtSignal()
    send_message_requested = pyqtSignal()
    load_template_requested = pyqtSignal()
    save_template_requested = pyqtSignal()
    open_path_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._links: list[LinkRecord] = []
        self._filtered_links: list[LinkRecord] = []
        self._groups: list[GroupTarget] = []
        self._filtered_groups: list[GroupTarget] = []
        self._checked_group_ids: set[str] = set()
        self._group_table_updating = False

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        self.stats_label = QLabel("Link: 0 | Link da tham gia: 0 | Nhom da tham gia: 0")
        layout.addWidget(self.stats_label)

        action_row = QHBoxLayout()
        refresh_button = QPushButton("Lam moi")
        open_all_links_button = QPushButton("Mo all_zalo_links")
        open_queue_button = QPushButton("Mo linknhom")
        open_groups_button = QPushButton("Mo groups.txt")
        open_joined_button = QPushButton("Mo nhomdathamgia")
        refresh_button.clicked.connect(self.refresh_requested.emit)
        open_all_links_button.clicked.connect(lambda: self.open_path_requested.emit("plugins/links_storage/all_zalo_links.txt"))
        open_queue_button.clicked.connect(lambda: self.open_path_requested.emit("linknhom.txt"))
        open_groups_button.clicked.connect(lambda: self.open_path_requested.emit("groups.txt"))
        open_joined_button.clicked.connect(lambda: self.open_path_requested.emit("nhomdathamgia.txt"))
        action_row.addWidget(refresh_button)
        action_row.addWidget(open_all_links_button)
        action_row.addWidget(open_queue_button)
        action_row.addWidget(open_groups_button)
        action_row.addWidget(open_joined_button)
        action_row.addStretch(1)
        layout.addLayout(action_row)

        splitter = QSplitter()
        splitter.setOrientation(Qt.Orientation.Horizontal)
        splitter.addWidget(self._build_links_panel())
        splitter.addWidget(self._build_groups_panel())
        splitter.setSizes([700, 720])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

        activity_box = QGroupBox("Nhat ky thao tac")
        activity_layout = QVBoxLayout(activity_box)
        self.activity_view = QPlainTextEdit()
        self.activity_view.setReadOnly(True)
        activity_layout.addWidget(self.activity_view)
        layout.addWidget(activity_box)

    def _build_links_panel(self) -> QWidget:
        panel = QGroupBox("Tim link group")
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)

        filter_row = QHBoxLayout()
        self.link_search_input = QLineEdit()
        self.link_search_input.setPlaceholderText("Tim theo link hoac source...")
        self.link_search_input.textChanged.connect(self._render_links)
        self.link_source_filter = QComboBox()
        self.link_source_filter.addItem("Tat ca", "all")
        self.link_source_filter.addItem("all_zalo_links", "all_zalo_links")
        self.link_source_filter.addItem("linknhom", "linknhom")
        self.link_source_filter.addItem("nhomdathamgia", "nhomdathamgia")
        self.link_source_filter.currentIndexChanged.connect(self._render_links)
        filter_row.addWidget(QLabel("Loc"))
        filter_row.addWidget(self.link_search_input, 1)
        filter_row.addWidget(self.link_source_filter)
        layout.addLayout(filter_row)

        self.link_table = QTableWidget(0, 4)
        self.link_table.setHorizontalHeaderLabels(["Link", "Nguon", "Da tham gia", "Group ID"])
        self.link_table.horizontalHeader().setStretchLastSection(True)
        self.link_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.link_table.verticalHeader().setVisible(False)
        self.link_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.link_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.link_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.link_table, 1)

        button_row = QHBoxLayout()
        join_button = QPushButton("Tham gia link da chon")
        join_button.clicked.connect(self.join_selected_requested.emit)
        button_row.addWidget(join_button)
        button_row.addStretch(1)
        layout.addLayout(button_row)

        self.join_status_label = QLabel("")
        self.join_status_label.setWordWrap(True)
        layout.addWidget(self.join_status_label)
        return panel

    def _build_groups_panel(self) -> QWidget:
        panel = QGroupBox("Nhan tin group")
        layout = QVBoxLayout(panel)
        layout.setSpacing(8)
        layout.setContentsMargins(10, 10, 10, 10)

        filter_row = QHBoxLayout()
        self.group_search_input = QLineEdit()
        self.group_search_input.setPlaceholderText("Tim theo group id, ten, source...")
        self.group_search_input.textChanged.connect(self._render_groups)
        filter_row.addWidget(QLabel("Loc"))
        filter_row.addWidget(self.group_search_input, 1)
        layout.addLayout(filter_row)

        self.group_table = QTableWidget(0, 5)
        self.group_table.setHorizontalHeaderLabels(["Chon", "Group ID", "Ten", "Nguon", "Link"])
        self.group_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.group_table.horizontalHeader().setStretchLastSection(True)
        self.group_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.group_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.group_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.group_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.group_table.verticalHeader().setVisible(False)
        self.group_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.group_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.group_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.group_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.group_table.setMaximumHeight(200)
        layout.addWidget(self.group_table, 0)

        template_box = QGroupBox("Noi dung gui group")
        template_layout = QVBoxLayout(template_box)
        template_layout.setSpacing(6)
        template_layout.setContentsMargins(8, 8, 8, 8)
        self.message_editor = QPlainTextEdit()
        self.message_editor.setPlaceholderText("Nhap noi dung can gui vao cac group da chon...")
        self.message_editor.setMaximumHeight(120)
        template_layout.addWidget(self.message_editor, 1)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        self.selected_groups_label = QLabel("0 group duoc chon")
        form.addRow("Chon", self.selected_groups_label)
        template_layout.addLayout(form)

        button_row = QHBoxLayout()
        button_row.setSpacing(5)
        load_button = QPushButton("Load")
        save_button = QPushButton("Save")
        send_button = QPushButton("Gui")
        load_button.setMaximumWidth(80)
        save_button.setMaximumWidth(80)
        send_button.setMaximumWidth(80)
        load_button.clicked.connect(self.load_template_requested.emit)
        save_button.clicked.connect(self.save_template_requested.emit)
        send_button.clicked.connect(self.send_message_requested.emit)
        button_row.addWidget(load_button)
        button_row.addWidget(save_button)
        button_row.addWidget(send_button)
        button_row.addStretch(1)
        template_layout.addLayout(button_row)
        layout.addWidget(template_box, 0)

        self.send_status_label = QLabel("")
        self.send_status_label.setWordWrap(True)
        self.send_status_label.setMaximumHeight(60)
        layout.addWidget(self.send_status_label, 0)

        self.group_table.itemSelectionChanged.connect(self._update_selected_group_label)
        self.group_table.itemChanged.connect(self._handle_group_item_changed)
        self.group_table.customContextMenuRequested.connect(self._show_group_context_menu)
        return panel

    def set_links(self, records: list[LinkRecord]) -> None:
        self._links = records
        self._render_links()
        self._update_stats()

    def set_groups(self, records: list[GroupTarget]) -> None:
        self._groups = records
        available_group_ids = {record.group_id for record in records}
        self._checked_group_ids.intersection_update(available_group_ids)
        self._render_groups()
        self._update_selected_group_label()
        self._update_stats()

    def selected_links(self) -> list[str]:
        selected_rows = sorted({index.row() for index in self.link_table.selectionModel().selectedRows()})
        return [self._filtered_links[row].link for row in selected_rows if 0 <= row < len(self._filtered_links)]

    def selected_group_ids(self) -> list[str]:
        if self._checked_group_ids:
            return [record.group_id for record in self._groups if record.group_id in self._checked_group_ids]
        selected_rows = self._selected_group_rows()
        return [self._filtered_groups[row].group_id for row in selected_rows if 0 <= row < len(self._filtered_groups)]

    def set_message_template(self, text: str) -> None:
        self.message_editor.setPlainText(text)

    def message_text(self) -> str:
        return self.message_editor.toPlainText()

    def set_join_status(self, text: str, error: bool = False) -> None:
        self._set_status(self.join_status_label, text, error)

    def set_send_status(self, text: str, error: bool = False) -> None:
        self._set_status(self.send_status_label, text, error)

    def append_activity(self, text: str) -> None:
        existing = self.activity_view.toPlainText().strip()
        combined = f"{existing}\n{text}".strip() if existing else text
        self.activity_view.setPlainText(combined)
        self.activity_view.verticalScrollBar().setValue(self.activity_view.verticalScrollBar().maximum())

    def _render_links(self) -> None:
        keyword = self.link_search_input.text().strip().lower()
        source_filter = str(self.link_source_filter.currentData() or "all")
        self._filtered_links = []
        for record in self._links:
            haystack = " ".join([record.link, record.sources, record.group_id]).lower()
            if keyword and keyword not in haystack:
                continue
            if source_filter != "all" and source_filter not in record.sources.split(", "):
                continue
            self._filtered_links.append(record)

        self.link_table.setRowCount(len(self._filtered_links))
        for row_index, record in enumerate(self._filtered_links):
            values = [
                record.link,
                record.sources,
                "Co" if record.joined else "Chua",
                record.group_id or "-",
            ]
            for column, value in enumerate(values):
                self.link_table.setItem(row_index, column, QTableWidgetItem(value))

    def _render_groups(self) -> None:
        keyword = self.group_search_input.text().strip().lower()
        self._filtered_groups = []
        for record in self._groups:
            haystack = " ".join([record.group_id, record.name, record.sources, record.link]).lower()
            if keyword and keyword not in haystack:
                continue
            self._filtered_groups.append(record)

        self._group_table_updating = True
        self.group_table.setRowCount(len(self._filtered_groups))
        for row_index, record in enumerate(self._filtered_groups):
            check_item = QTableWidgetItem()
            check_item.setFlags(
                Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable
            )
            check_item.setCheckState(
                Qt.CheckState.Checked if record.group_id in self._checked_group_ids else Qt.CheckState.Unchecked
            )
            check_item.setData(Qt.ItemDataRole.UserRole, record.group_id)
            self.group_table.setItem(row_index, 0, check_item)

            values = [
                record.group_id,
                record.name or "-",
                record.sources,
                record.link or "-",
            ]
            for column, value in enumerate(values, start=1):
                self.group_table.setItem(row_index, column, QTableWidgetItem(value))
        self._group_table_updating = False
        self._update_selected_group_label()

    def _update_stats(self) -> None:
        joined_count = sum(1 for item in self._links if item.joined)
        self.stats_label.setText(vi(f"Link: {len(self._links)} | Link da tham gia: {joined_count} | Nhom da tham gia: {len(self._groups)}"))

    def _update_selected_group_label(self) -> None:
        self.selected_groups_label.setText(vi(f"{len(self.selected_group_ids())} group duoc chon"))

    def _selected_group_rows(self) -> list[int]:
        selection_model = self.group_table.selectionModel()
        if selection_model is None:
            return []
        return sorted({index.row() for index in selection_model.selectedRows()})

    def _set_group_rows_checked(self, rows: list[int], checked: bool) -> None:
        self._group_table_updating = True
        for row in rows:
            if not (0 <= row < len(self._filtered_groups)):
                continue
            group_id = self._filtered_groups[row].group_id
            if checked:
                self._checked_group_ids.add(group_id)
            else:
                self._checked_group_ids.discard(group_id)
            item = self.group_table.item(row, 0)
            if item is not None:
                item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self._group_table_updating = False
        self._update_selected_group_label()

    def _handle_group_item_changed(self, item: QTableWidgetItem) -> None:
        if self._group_table_updating or item.column() != 0:
            return
        group_id = str(item.data(Qt.ItemDataRole.UserRole) or "").strip()
        if not group_id:
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._checked_group_ids.add(group_id)
        else:
            self._checked_group_ids.discard(group_id)
        self._update_selected_group_label()

    def _show_group_context_menu(self, position) -> None:
        menu = QMenu(self)
        current_row = self.group_table.rowAt(position.y())
        selected_rows = self._selected_group_rows()

        choose_current = menu.addAction(vi("Chon nhom"))
        unchoose_current = menu.addAction(vi("Bo chon nhom"))
        menu.addSeparator()
        choose_highlighted = menu.addAction(vi("Chon nhom boi den"))
        unchoose_highlighted = menu.addAction(vi("Bo chon nhom boi den"))
        menu.addSeparator()
        choose_all = menu.addAction(vi("Chon tat ca nhom"))
        unchoose_all = menu.addAction(vi("Bo chon tat ca nhom"))

        has_current = current_row >= 0
        has_selected_rows = bool(selected_rows)
        has_groups = bool(self._filtered_groups)

        choose_current.setEnabled(has_current)
        unchoose_current.setEnabled(has_current)
        choose_highlighted.setEnabled(has_selected_rows)
        unchoose_highlighted.setEnabled(has_selected_rows)
        choose_all.setEnabled(has_groups)
        unchoose_all.setEnabled(has_groups)

        chosen = menu.exec(self.group_table.viewport().mapToGlobal(position))
        if chosen is None:
            return
        if chosen == choose_current and has_current:
            self._set_group_rows_checked([current_row], True)
        elif chosen == unchoose_current and has_current:
            self._set_group_rows_checked([current_row], False)
        elif chosen == choose_highlighted and has_selected_rows:
            self._set_group_rows_checked(selected_rows, True)
        elif chosen == unchoose_highlighted and has_selected_rows:
            self._set_group_rows_checked(selected_rows, False)
        elif chosen == choose_all and has_groups:
            self._set_group_rows_checked(list(range(len(self._filtered_groups))), True)
        elif chosen == unchoose_all and has_groups:
            self._set_group_rows_checked(list(range(len(self._filtered_groups))), False)

    def _set_status(self, label: QLabel, text: str, error: bool) -> None:
        label.setStyleSheet(f"color:{'#dc2626' if error else '#0f766e'}; font-weight:600;")
        label.setText(vi(text))
