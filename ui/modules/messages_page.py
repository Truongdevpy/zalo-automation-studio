from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from core.account_service import SessionProfile
from ui.modules.common import ClassicWorkspacePage


class MessagesPage(ClassicWorkspacePage):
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
                    "status": "Chế độ nhắn tin theo số điện thoại.",
                },
                "friends": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách bạn bè",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên", "Giới tính", "Ngày sinh", "Phone", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách bạn bè",
                    "fresh_method": "getAllFriends",
                    "cached_rows": [
                        {"name": "Mai Anh", "gender": "Nữ", "birthday": "22/08/2003", "phone": "0568861550", "account": "Mai Anh", "status": "Dữ liệu cũ"},
                        {"name": "Lam Anh", "gender": "Nam", "birthday": "02/11/2005", "phone": "0562698309", "account": "Lam Anh", "status": "Dữ liệu cũ"},
                    ],
                    "fresh_rows": [
                        {"name": "Mai Anh", "gender": "Nữ", "birthday": "22/08/2003", "phone": "0568861550", "account": "Mai Anh", "status": "Mới quét"},
                        {"name": "Hoàng", "gender": "Nữ", "birthday": "15/05/2001", "phone": "0922288417", "account": "Hoàng", "status": "Mới quét"},
                        {"name": "Trúc Linh", "gender": "Nữ", "birthday": "11/09/2002", "phone": "0988123456", "account": "Trúc Linh", "status": "Mới quét"},
                    ],
                    "status": "Chế độ nhắn tin theo bạn bè.",
                },
                "groups": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên nhóm", "Members", "Link", "Vai trò", "Khóa nhắn tin", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {
                            "avatar": "👥",
                            "name": "Nhóm Sale 1",
                            "members": "126",
                            "link": "https://zalo.me/g/sale-1",
                            "role": "Admin",
                            "mute": "Tắt",
                            "account": "Mai Anh",
                            "status": "Dữ liệu cũ",
                        },
                        {
                            "avatar": "👥",
                            "name": "Nhóm CSKH",
                            "members": "58",
                            "link": "https://zalo.me/g/cskh",
                            "role": "Member",
                            "mute": "Bật",
                            "account": "Lam Anh",
                            "status": "Dữ liệu cũ",
                        },
                    ],
                    "fresh_rows": [
                        {
                            "avatar": "👥",
                            "name": "Nhóm Sale 1",
                            "members": "126",
                            "link": "https://zalo.me/g/sale-1",
                            "role": "Admin",
                            "mute": "Tắt",
                            "account": "Mai Anh",
                            "status": "Mới quét",
                        },
                        {
                            "avatar": "👥",
                            "name": "Nhóm CSKH",
                            "members": "58",
                            "link": "https://zalo.me/g/cskh",
                            "role": "Member",
                            "mute": "Bật",
                            "account": "Lam Anh",
                            "status": "Mới quét",
                        },
                        {
                            "avatar": "👥",
                            "name": "Nhóm VIP 2026",
                            "members": "214",
                            "link": "https://zalo.me/g/vip-2026",
                            "role": "Deputy",
                            "mute": "Tắt",
                            "account": "Hoàng",
                            "status": "Mới quét",
                        },
                    ],
                    "status": "Chế độ nhắn tin theo nhóm.",
                },
                "classified": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách hội thoại",
                    "input_label": "Chọn thể phân loại (0):",
                    "use_inline_combo": True,
                    "inline_combo_options": [
                        {"label": "Chọn thể phân loại...", "value": ""},
                        {"label": "Khách hàng mới", "value": "new_customer"},
                        {"label": "Khách hàng tiềm năng", "value": "potential"},
                        {"label": "Đã chốt đơn", "value": "closed"},
                    ],
                    "inline_combo_placeholder": "Chọn thể phân loại...",
                    "input_button": "Load hội thoại",
                    "account_context_loader_label": "Load danh sách thể phân loại",
                    "account_context_loader_direct": True,
                    "fresh_method": "getLabels",
                    "inline_combo_rows": {
                        "new_customer": [
                            {"avatar": "👤", "name": "Mai Anh", "type": "Khách hàng mới", "account": "Mai Anh", "status": "Chưa xử lý"},
                            {"avatar": "👤", "name": "Lam Anh", "type": "Khách hàng mới", "account": "Lam Anh", "status": "Đang theo dõi"},
                        ],
                        "potential": [
                            {"avatar": "👤", "name": "Hoàng", "type": "Khách hàng tiềm năng", "account": "Hoàng", "status": "Đang trao đổi"},
                            {"avatar": "👤", "name": "Trúc Linh", "type": "Khách hàng tiềm năng", "account": "Mai Anh", "status": "Chờ phản hồi"},
                        ],
                        "closed": [
                            {"avatar": "👤", "name": "Ngọc Hà", "type": "Đã chốt đơn", "account": "Lam Anh", "status": "Hoàn tất"},
                        ],
                    },
                    "lower_columns": ["Chọn", "STT", "ID", "Tên", "Loại", "Members", "Tài khoản", "Trạng Thái"],
                    "status": "Chế độ nhắn tin theo thể phân loại.",
                },
                "group_members": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_secondary_title": "Danh sách thành viên nhóm",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên nhóm", "Members", "Link", "Vai trò", "Khóa nhắn tin", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {
                            "avatar": "👥",
                            "name": "Nhóm Sale 1",
                            "members": "126",
                            "link": "https://zalo.me/g/sale-1",
                            "role": "Admin",
                            "mute": "Tắt",
                            "account": "Mai Anh",
                            "status": "Dữ liệu cũ",
                        },
                        {
                            "avatar": "👥",
                            "name": "Nhóm CSKH",
                            "members": "58",
                            "link": "https://zalo.me/g/cskh",
                            "role": "Member",
                            "mute": "Bật",
                            "account": "Lam Anh",
                            "status": "Dữ liệu cũ",
                        },
                    ],
                    "fresh_rows": [
                        {
                            "avatar": "👥",
                            "name": "Nhóm Sale 1",
                            "members": "126",
                            "link": "https://zalo.me/g/sale-1",
                            "role": "Admin",
                            "mute": "Tắt",
                            "account": "Mai Anh",
                            "status": "Mới quét",
                        },
                        {
                            "avatar": "👥",
                            "name": "Nhóm CSKH",
                            "members": "58",
                            "link": "https://zalo.me/g/cskh",
                            "role": "Member",
                            "mute": "Bật",
                            "account": "Lam Anh",
                            "status": "Mới quét",
                        },
                        {
                            "avatar": "👥",
                            "name": "Nhóm VIP 2026",
                            "members": "214",
                            "link": "https://zalo.me/g/vip-2026",
                            "role": "Deputy",
                            "mute": "Tắt",
                            "account": "Hoàng",
                            "status": "Mới quét",
                        },
                    ],
                    "lower_context_loader_label": "Load thành viên nhóm",
                    "lower_context_columns": ["Chọn", "STT", "Avatar", "Tên", "Giới tính", "Ngày sinh", "Phone", "Vai trò", "Trạng Thái"],
                    "lower_context_mapping_key": "name",
                    "lower_context_rows": {
                        "Nhóm Sale 1": [
                            {"avatar": "👤", "name": "Mai Anh", "role": "Admin", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Lan Chi", "role": "Member", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Bảo Minh", "role": "Member", "status": "Tạm ẩn"},
                        ],
                        "Nhóm CSKH": [
                            {"avatar": "👤", "name": "Lam Anh", "role": "Member", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Tuấn Anh", "role": "Member", "status": "Hoạt động"},
                        ],
                        "Nhóm VIP 2026": [
                            {"avatar": "👤", "name": "Hoàng", "role": "Deputy", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Ngọc Hà", "role": "Member", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Trúc Linh", "role": "Member", "status": "Chờ duyệt"},
                        ],
                    },
                    "status": "Chế độ nhắn tin theo thành viên nhóm.",
                },
            }
        )
        self.set_view_mode("phone")
        self.run_button.clicked.connect(self._emit_default_action)
        self.refresh_button.clicked.connect(lambda: self.set_status("Đã tải lại danh sách.", error=False))

    def load_profiles(self, profiles: Iterable[SessionProfile]) -> None:
        super().load_profiles(profiles)

    def show_result(self, payload: object, *, error: bool = False) -> None:
        super().show_result(payload, error=error)

    def set_view_mode(self, mode: str) -> None:
        super().set_view_mode(mode)

    def _emit_default_action(self) -> None:
        self.set_status("Đã sẵn sàng chạy thao tác nhắn tin.", error=False)
