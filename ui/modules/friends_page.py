from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from core.account_service import SessionProfile
from ui.modules.common import ClassicWorkspacePage


class FriendsPage(ClassicWorkspacePage):
    execute_requested = pyqtSignal(str, str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.set_mode_definitions(
            {
                "phone": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách SĐT",
                    "input_button": "Nhập danh sách SĐT",
                    "use_phone_dialog": True,
                    "lower_columns": ["Chọn", "STT", "Phone", "Trạng Thái"],
                    "status": "Chế độ kết bạn theo số điện thoại.",
                },
                "group_members": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_secondary_title": "Danh sách thành viên nhóm",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên nhóm", "Members", "Link", "Vai trò", "Khóa nhắn tin", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {"avatar": "👥", "name": "Nhóm CSKH", "members": "58", "link": "https://zalo.me/g/cskh", "role": "Member", "mute": "Bật", "account": "Lam Anh", "status": "Dữ liệu cũ"},
                        {"avatar": "👥", "name": "Nhóm Sale 1", "members": "126", "link": "https://zalo.me/g/sale-1", "role": "Admin", "mute": "Tắt", "account": "Mai Anh", "status": "Dữ liệu cũ"},
                    ],
                    "fresh_rows": [
                        {"avatar": "👥", "name": "Nhóm CSKH", "members": "58", "link": "https://zalo.me/g/cskh", "role": "Member", "mute": "Bật", "account": "Lam Anh", "status": "Mới quét"},
                        {"avatar": "👥", "name": "Nhóm Sale 1", "members": "126", "link": "https://zalo.me/g/sale-1", "role": "Admin", "mute": "Tắt", "account": "Mai Anh", "status": "Mới quét"},
                        {"avatar": "👥", "name": "Nhóm VIP 2026", "members": "214", "link": "https://zalo.me/g/vip-2026", "role": "Deputy", "mute": "Tắt", "account": "Hoàng", "status": "Mới quét"},
                    ],
                    "lower_context_loader_label": "Load thành viên nhóm",
                    "lower_context_columns": ["Chọn", "STT", "Avatar", "Tên", "Vai trò", "Trạng Thái"],
                    "lower_context_mapping_key": "name",
                    "lower_context_rows": {
                        "Nhóm CSKH": [
                            {"avatar": "👤", "name": "Lam Anh", "role": "Member", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Tuấn Anh", "role": "Member", "status": "Hoạt động"},
                        ],
                        "Nhóm Sale 1": [
                            {"avatar": "👤", "name": "Mai Anh", "role": "Admin", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Lan Chi", "role": "Member", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Bảo Minh", "role": "Member", "status": "Tạm ẩn"},
                        ],
                        "Nhóm VIP 2026": [
                            {"avatar": "👤", "name": "Hoàng", "role": "Deputy", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Ngọc Hà", "role": "Member", "status": "Hoạt động"},
                        ],
                    },
                    "status": "Chế độ kết bạn theo thành viên nhóm.",
                },
                "suggested": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách gợi ý kết bạn",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên", "Thời gian", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách gợi ý kết bạn",
                    "account_context_loader_direct": True,
                    "fresh_rows": [
                        {"avatar": "👤", "name": "Ngọc Hà", "time": "12:15", "account": "Mai Anh", "status": "Mới"},
                        {"avatar": "👤", "name": "Khánh Vy", "time": "12:17", "account": "Lam Anh", "status": "Mới"},
                    ],
                    "status": "Chế độ kết bạn theo gợi ý.",
                },
                "incoming": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách lời mời kết bạn",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên", "Nội dung", "Thời gian", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách lời mời kết bạn",
                    "account_context_loader_direct": True,
                    "fresh_rows": [
                        {"avatar": "👤", "name": "Gia Bảo", "content": "Cho mình làm quen nhé", "time": "11:42", "account": "Mai Anh", "status": "Chờ xác nhận"},
                        {"avatar": "👤", "name": "Ngân Hà", "content": "Kết bạn trao đổi công việc", "time": "13:10", "account": "Lam Anh", "status": "Chờ xác nhận"},
                    ],
                    "status": "Chế độ xác nhận kết bạn.",
                },
                "outgoing": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách lời mời kết bạn đã gửi",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên", "Nội dung", "Thời gian", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách lời mời kết bạn đã gửi",
                    "account_context_loader_direct": True,
                    "fresh_rows": [
                        {"avatar": "👤", "name": "Trần Vy", "content": "Kết nối để trao đổi", "time": "09:25", "account": "Hoàng", "status": "Đã gửi"},
                        {"avatar": "👤", "name": "Minh Tú", "content": "Mời kết bạn", "time": "10:05", "account": "Mai Anh", "status": "Đã gửi"},
                    ],
                    "status": "Chế độ thu hồi lời mời kết bạn.",
                },
            }
        )
        self.set_view_mode("phone")
        self.run_button.clicked.connect(lambda: self.set_status("Đã sẵn sàng chạy thao tác kết bạn.", error=False))
        self.refresh_button.clicked.connect(lambda: self.set_status("Đã tải lại danh sách.", error=False))

    def load_profiles(self, profiles: Iterable[SessionProfile]) -> None:
        super().load_profiles(profiles)

    def show_result(self, payload: object, *, error: bool = False) -> None:
        super().show_result(payload, error=error)

    def set_view_mode(self, mode: str) -> None:
        super().set_view_mode(mode)
