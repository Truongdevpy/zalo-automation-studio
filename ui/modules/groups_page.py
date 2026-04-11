from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget

from core.account_service import SessionProfile
from ui.modules.common import ClassicWorkspacePage


class GroupsPage(ClassicWorkspacePage):
    execute_requested = pyqtSignal(str, str, object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.set_mode_definitions(
            {
                "search_links": {
                    "page_title": "Cấu hình",
                    "lower_title": "Danh sách link nhóm zalo",
                    "input_button": "Nhập danh sách link nhóm",
                    "use_phone_dialog": False,
                    "lower_columns": ["Chọn", "STT", "Link nhóm", "Trạng Thái"],
                    "fresh_rows": [
                        {"text": "https://zalo.me/g/bjneda595", "status": "Success: 1"},
                        {"text": "https://zalo.me/g/geoha775", "status": "Success: 2"},
                        {"text": "https://zalo.me/g/hwvvvg", "status": "Success: 5"},
                    ],
                    "status": "Chế độ tìm kiếm link nhóm zalo.",
                },
                "interact_links": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách thành viên nhóm",
                    "input_label": "Nhập link nhóm:",
                    "input_button": "Quét thành viên nhóm",
                    "input_placeholder": "",
                    "lower_columns": ["Chọn", "STT", "Avatar", "Tên", "Vai trò", "Trạng Thái"],
                    "status": "Chế độ tương tác link nhóm.",
                },
                "join_group": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách link nhóm zalo",
                    "input_button": "Nhập danh sách link nhóm",
                    "lower_columns": ["Chọn", "STT", "Link nhóm", "Trạng Thái"],
                    "fresh_rows": [
                        {"text": "https://zalo.me/g/bjneda595", "status": "Success: 1"},
                        {"text": "https://zalo.me/g/geoha775", "status": "Success: 2"},
                    ],
                    "status": "Chế độ tham gia nhóm.",
                },
                "invite_friends": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_secondary_title": "Danh sách bạn bè",
                    "lower_columns": ["Chọn", "STT", "Tên nhóm", "Members", "Link", "Vai trò", "Khóa nhắn tin", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {"name": "Nhóm Sale 1", "members": "126", "link": "https://zalo.me/g/sale-1", "role": "Admin", "mute": "Tắt", "account": "Mai Anh", "status": "Dữ liệu cũ"},
                        {"name": "Nhóm CSKH", "members": "58", "link": "https://zalo.me/g/cskh", "role": "Member", "mute": "Bật", "account": "Lam Anh", "status": "Dữ liệu cũ"},
                    ],
                    "fresh_rows": [
                        {"name": "Nhóm Sale 1", "members": "126", "link": "https://zalo.me/g/sale-1", "role": "Admin", "mute": "Tắt", "account": "Mai Anh", "status": "Mới quét"},
                        {"name": "Nhóm VIP 2026", "members": "214", "link": "https://zalo.me/g/vip-2026", "role": "Deputy", "mute": "Tắt", "account": "Hoàng", "status": "Mới quét"},
                    ],
                    "lower_context_loader_label": "Load danh sách bạn bè",
                    "lower_context_columns": ["Chọn", "STT", "Avatar", "Tên", "Giới tính", "Ngày sinh", "Phone", "Tài khoản", "Trạng Thái"],
                    "lower_context_mapping_key": "name",
                    "lower_context_rows": {
                        "Nhóm Sale 1": [
                            {"avatar": "👤", "name": "Mai Anh", "gender": "Nữ", "birthday": "22/08/2003", "phone": "0568861550", "account": "Mai Anh", "status": "Hoạt động"},
                            {"avatar": "👤", "name": "Lan Chi", "gender": "Nữ", "birthday": "03/04/2002", "phone": "0978112233", "account": "Mai Anh", "status": "Hoạt động"},
                        ],
                        "Nhóm CSKH": [
                            {"avatar": "👤", "name": "Lam Anh", "gender": "Nam", "birthday": "02/11/2005", "phone": "0562698309", "account": "Lam Anh", "status": "Hoạt động"},
                        ],
                        "Nhóm VIP 2026": [
                            {"avatar": "👤", "name": "Hoàng", "gender": "Nữ", "birthday": "15/05/2001", "phone": "0922288417", "account": "Hoàng", "status": "Hoạt động"},
                        ],
                    },
                    "status": "Chế độ mời bạn bè vào nhóm.",
                },
                "invite_phones": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_secondary_title": "Danh sách số điện thoại",
                    "lower_columns": ["Chọn", "STT", "Tên nhóm", "Members", "Link", "Vai trò", "Khóa nhắn tin", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {"name": "Nhóm Sale 1", "members": "126", "link": "https://zalo.me/g/sale-1", "role": "Admin", "mute": "Tắt", "account": "Mai Anh", "status": "Dữ liệu cũ"},
                    ],
                    "fresh_rows": [
                        {"name": "Nhóm Sale 1", "members": "126", "link": "https://zalo.me/g/sale-1", "role": "Admin", "mute": "Tắt", "account": "Mai Anh", "status": "Mới quét"},
                        {"name": "Nhóm CSKH", "members": "58", "link": "https://zalo.me/g/cskh", "role": "Member", "mute": "Bật", "account": "Lam Anh", "status": "Mới quét"},
                    ],
                    "status": "Chế độ mời số điện thoại vào nhóm.",
                },
                "invite_members": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_secondary_title": "Danh sách thành viên nhóm khác",
                    "lower_columns": ["Chọn", "STT", "Tên nhóm", "Members", "Link", "Vai trò", "Khóa nhắn tin", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {"name": "Nhóm Sale 1", "members": "126", "link": "https://zalo.me/g/sale-1", "role": "Admin", "mute": "Tắt", "account": "Mai Anh", "status": "Dữ liệu cũ"},
                    ],
                    "fresh_rows": [
                        {"name": "Nhóm VIP 2026", "members": "214", "link": "https://zalo.me/g/vip-2026", "role": "Deputy", "mute": "Tắt", "account": "Hoàng", "status": "Mới quét"},
                    ],
                    "status": "Chế độ mời thành viên nhóm khác.",
                },
                "approve_members": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_secondary_title": "Danh sách thành viên chờ phê duyệt",
                    "lower_columns": ["Chọn", "STT", "Tên nhóm", "Members", "Link", "Vai trò", "Khóa nhắn tin", "Tài khoản", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {"name": "Nhóm VIP 2026", "members": "214", "link": "https://zalo.me/g/vip-2026", "role": "Deputy", "mute": "Tắt", "account": "Hoàng", "status": "Dữ liệu cũ"},
                    ],
                    "fresh_rows": [
                        {"name": "Nhóm VIP 2026", "members": "214", "link": "https://zalo.me/g/vip-2026", "role": "Deputy", "mute": "Tắt", "account": "Hoàng", "status": "Mới quét"},
                    ],
                    "status": "Chế độ phê duyệt thành viên nhóm.",
                },
                "leave_group": {
                    "page_title": "Quản lý tài khoản",
                    "lower_title": "Danh sách nhóm",
                    "lower_columns": ["Chọn", "STT", "Tên nhóm", "Trạng Thái"],
                    "account_context_loader_label": "Load danh sách nhóm",
                    "fresh_method": "getAllGroups",
                    "cached_rows": [
                        {"name": "Nhóm CSKH", "status": "Dữ liệu cũ"},
                        {"name": "Nhóm Sale 1", "status": "Dữ liệu cũ"},
                    ],
                    "fresh_rows": [
                        {"name": "Nhóm CSKH", "status": "Mới quét"},
                        {"name": "Nhóm VIP 2026", "status": "Mới quét"},
                    ],
                    "status": "Chế độ rời nhóm.",
                },
            }
        )
        self.set_view_mode("search_links")
        self.run_button.clicked.connect(lambda: self.set_status("Đã sẵn sàng chạy thao tác nhóm.", error=False))
        self.refresh_button.clicked.connect(lambda: self.set_status("Đã tải lại danh sách.", error=False))

    def load_profiles(self, profiles: Iterable[SessionProfile]) -> None:
        super().load_profiles(profiles)

    def show_result(self, payload: object, *, error: bool = False) -> None:
        super().show_result(payload, error=error)

    def set_view_mode(self, mode: str) -> None:
        super().set_view_mode(mode)
