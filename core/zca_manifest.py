from __future__ import annotations

from dataclasses import dataclass
from typing import Any


DOCS_BASE = "https://tdung.gitbook.io/zca-js"


@dataclass(slots=True)
class ZcaMethodSpec:
    name: str
    category: str
    docs_url: str
    summary: str
    default_args: list[Any]


@dataclass(slots=True)
class ZcaListenerSpec:
    name: str
    docs_url: str
    summary: str


CATEGORY_METHODS: dict[str, list[str]] = {
    "Dang nhap / Tai khoan": [
        "fetchAccountInfo",
        "getContext",
        "getCookie",
        "getOwnId",
        "getQR",
        "keepAlive",
        "lastOnline",
        "changeAccountAvatar",
        "deleteAvatar",
        "reuseAvatar",
        "getAvatarList",
        "updateProfile",
        "updateSettings",
        "updateLang",
        "blockViewFeed",
    ],
    "Nhan tin": [
        "sendMessage",
        "sendLink",
        "sendSticker",
        "sendVoice",
        "sendVideo",
        "sendCard",
        "sendBankCard",
        "uploadAttachment",
        "forwardMessage",
        "deleteMessage",
        "undo",
        "addReaction",
        "sendSeenEvent",
        "sendTypingEvent",
        "sendDeliveredEvent",
    ],
    "Ket ban / User": [
        "findUser",
        "getAllFriends",
        "getUserInfo",
        "sendFriendRequest",
        "acceptFriendRequest",
        "undoFriendRequest",
        "removeFriend",
        "blockUser",
        "unblockUser",
        "changeFriendAlias",
        "removeFriendAlias",
        "getFriendRequestStatus",
        "getSentFriendRequest",
        "getFriendRecommendations",
        "getRelatedFriendGroup",
        "getAliasList",
        "getFriendBoardList",
    ],
    "Nhom": [
        "getAllGroups",
        "getGroupInfo",
        "getGroupMembersInfo",
        "getGroupLinkInfo",
        "getGroupLinkDetail",
        "parseLink",
        "joinGroupLink",
        "joinGroupInviteBox",
        "getGroupInviteBoxInfo",
        "getGroupInviteBoxList",
        "deleteGroupInviteBox",
        "leaveGroup",
        "createGroup",
        "disperseGroup",
        "addUserToGroup",
        "removeUserFromGroup",
        "inviteUserToGroups",
    ],
    "Quan tri nhom": [
        "changeGroupAvatar",
        "changeGroupName",
        "changeGroupOwner",
        "addGroupDeputy",
        "removeGroupDeputy",
        "getPendingGroupMembers",
        "reviewPendingMemberRequest",
        "getGroupBlockedMember",
        "addGroupBlockedMember",
        "removeGroupBlockedMember",
        "enableGroupLink",
        "disableGroupLink",
        "updateGroupSettings",
        "createNote",
        "editNote",
        "getListBoard",
        "createPoll",
        "getPollDetail",
        "lockPoll",
        "createReminder",
        "editReminder",
        "getListReminder",
        "getReminder",
        "getReminderResponses",
        "removeReminder",
    ],
    "Tien ich chat": [
        "deleteChat",
        "getArchivedChatList",
        "getAutoDeleteChat",
        "updateAutoDeleteChat",
        "getMute",
        "setMute",
        "getPinConversations",
        "setPinnedConversations",
        "getHiddenConversations",
        "setHiddenConversations",
        "updateHiddenConversPin",
        "resetHiddenConversPin",
        "addUnreadMark",
        "getUnreadMark",
        "removeUnreadMark",
        "addQuickMessage",
        "getQuickMessageList",
        "updateQuickMessage",
        "removeQuickMessage",
        "createAutoReply",
        "getAutoReplyList",
        "updateAutoReply",
        "deleteAutoReply",
        "getLabels",
        "updateLabels",
    ],
    "ZBusiness / Catalog": [
        "getBizAccount",
        "createCatalog",
        "getCatalogList",
        "updateCatalog",
        "deleteCatalog",
        "createProductCatalog",
        "getProductCatalogList",
        "updateProductCatalog",
        "deleteProductCatalog",
        "uploadProductPhoto",
    ],
    "Nang cao": [
        "custom",
        "sendReport",
        "getStickers",
        "getStickersDetail",
    ],
}


LISTENER_SPECS: list[ZcaListenerSpec] = [
    ZcaListenerSpec("message", f"{DOCS_BASE}/listener/message", "Lang nghe tin nhan realtime"),
    ZcaListenerSpec("reaction", f"{DOCS_BASE}/listener/reaction", "Lang nghe reaction"),
    ZcaListenerSpec("undo", f"{DOCS_BASE}/listener/undo", "Lang nghe thu hoi tin nhan"),
    ZcaListenerSpec("group_event", f"{DOCS_BASE}/listener/group_event", "Lang nghe su kien nhom"),
]


METHOD_OVERRIDES: dict[str, dict[str, Any]] = {
    "sendMessage": {
        "summary": "Gui text hoac MessageContent toi user/group",
        "default_args": ["Xin chao tu desktop manager", "THREAD_ID", "$ThreadType.Group"],
    },
    "sendLink": {
        "summary": "Gui link vao thread",
        "default_args": ["https://example.com", "THREAD_ID", "$ThreadType.Group"],
    },
    "sendSticker": {
        "summary": "Gui sticker toi thread",
        "default_args": ["STICKER_ID", "THREAD_ID", "$ThreadType.Group"],
    },
    "sendVoice": {
        "summary": "Gui file am thanh toi thread",
        "default_args": [{"$path": "assets/sample.mp3"}, "THREAD_ID", "$ThreadType.Group"],
    },
    "sendVideo": {
        "summary": "Gui file video toi thread",
        "default_args": [{"$path": "assets/sample.mp4"}, "THREAD_ID", "$ThreadType.Group"],
    },
    "sendCard": {
        "summary": "Gui danh thiep user",
        "default_args": ["USER_ID", "THREAD_ID", "$ThreadType.Group"],
    },
    "sendBankCard": {
        "summary": "Gui the ngan hang",
        "default_args": ["BANK_CARD_ID", "THREAD_ID", "$ThreadType.Group"],
    },
    "uploadAttachment": {
        "summary": "Upload file media/attachment",
        "default_args": [[{"$path": "README.md"}], "THREAD_ID", "$ThreadType.Group"],
    },
    "findUser": {
        "summary": "Tim user theo so dien thoai hoac keyword",
        "default_args": ["0900000000"],
    },
    "getUserInfo": {
        "summary": "Lay thong tin user theo danh sach uid",
        "default_args": [["USER_ID"]],
    },
    "getAllGroups": {
        "summary": "Lay danh sach toan bo nhom da tham gia",
        "default_args": [],
    },
    "getGroupInfo": {
        "summary": "Lay thong tin 1 nhom",
        "default_args": ["GROUP_ID"],
    },
    "getGroupMembersInfo": {
        "summary": "Lay thong tin thanh vien nhom",
        "default_args": ["GROUP_ID"],
    },
    "getGroupLinkInfo": {
        "summary": "Phan tich link nhom tu URL",
        "default_args": [{"link": "https://zalo.me/g/abcxyz"}],
    },
    "getGroupLinkDetail": {
        "summary": "Lay thong tin link cua nhom theo groupId",
        "default_args": ["GROUP_ID"],
    },
    "joinGroupLink": {
        "summary": "Tham gia nhom bang link",
        "default_args": ["https://zalo.me/g/abcxyz"],
    },
    "joinGroupInviteBox": {
        "summary": "Tham gia nhom tu invite box",
        "default_args": ["INVITE_BOX_ID"],
    },
    "leaveGroup": {
        "summary": "Roi nhom",
        "default_args": ["GROUP_ID"],
    },
    "createGroup": {
        "summary": "Tao nhom moi",
        "default_args": [["USER_ID_1", "USER_ID_2"], "Ten nhom moi"],
    },
    "addUserToGroup": {
        "summary": "Them user vao nhom",
        "default_args": [["USER_ID_1"], "GROUP_ID"],
    },
    "removeUserFromGroup": {
        "summary": "Xoa user khoi nhom",
        "default_args": [["USER_ID_1"], "GROUP_ID"],
    },
    "inviteUserToGroups": {
        "summary": "Moi user vao nhieu nhom",
        "default_args": [["USER_ID_1"], ["GROUP_ID_1"]],
    },
    "updateGroupSettings": {
        "summary": "Cap nhat setting nhom",
        "default_args": ["GROUP_ID", {"lockSendMsg": False}],
    },
    "createNote": {
        "summary": "Tao ghi chu nhom",
        "default_args": ["GROUP_ID", "Noi dung ghi chu"],
    },
    "createPoll": {
        "summary": "Tao poll trong nhom",
        "default_args": [
            "GROUP_ID",
            {
                "question": "Ban chon phuong an nao?",
                "options": ["A", "B"],
            },
        ],
    },
    "createReminder": {
        "summary": "Tao nhac hen nhom",
        "default_args": [
            "GROUP_ID",
            {
                "title": "Hop nhom",
                "timestamp": 1893456000000,
            },
        ],
    },
    "sendFriendRequest": {
        "summary": "Gui loi moi ket ban",
        "default_args": ["Xin chao", "USER_ID"],
    },
    "acceptFriendRequest": {
        "summary": "Dong y loi moi ket ban",
        "default_args": ["USER_ID"],
    },
    "custom": {
        "summary": "Goi custom API theo zca-js",
        "default_args": [],
    },
}


def _docs_url(name: str) -> str:
    return f"{DOCS_BASE}/api/{name.lower()}"


def build_method_specs() -> list[ZcaMethodSpec]:
    specs: list[ZcaMethodSpec] = []
    for category, methods in CATEGORY_METHODS.items():
        for method_name in methods:
            override = METHOD_OVERRIDES.get(method_name, {})
            specs.append(
                ZcaMethodSpec(
                    name=method_name,
                    category=category,
                    docs_url=_docs_url(method_name),
                    summary=str(override.get("summary") or method_name),
                    default_args=list(override.get("default_args") or []),
                )
            )
    return specs


ZCA_METHOD_SPECS = build_method_specs()
