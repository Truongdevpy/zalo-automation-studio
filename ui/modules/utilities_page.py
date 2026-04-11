from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from core.account_service import SessionProfile
from ui.modules.common import ClassicWorkspacePage


class UtilitiesPage(ClassicWorkspacePage):
    execute_requested = pyqtSignal(str, str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.set_mode_definitions(
            {
                "check_phone": {
                    "page_title": "Cấu hình",
                    "lower_title": "",
                    "lower_columns": ["Chọn", "STT", "Số điện thoại", "Avatar", "Tên zalo", "Giới tính", "Ngày sinh", "Giới thiệu", "Trạng thái"],
                    "status": "Chế độ kiểm tra SĐT liên kết zalo.",
                }
            }
        )
        self.set_view_mode("check_phone")
        self.run_button.setText("Start")
        self.config_button.setText("Xuất Excel")
        self.tools_button.setText("Xuất Txt")
        self.refresh_button.clicked.connect(lambda: self.set_status("Đã tải lại danh sách.", error=False))
        self.run_button.clicked.connect(lambda: self.set_status("Đã sẵn sàng kiểm tra số điện thoại.", error=False))

    def load_profiles(self, profiles: Iterable[SessionProfile]) -> None:
        super().load_profiles(profiles)

    def show_result(self, payload: object, *, error: bool = False) -> None:
        super().show_result(payload, error=error)

    def set_view_mode(self, mode: str) -> None:
        super().set_view_mode(mode)
