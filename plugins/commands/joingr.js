module.exports.config = {
    name: "joingr",
    aliases: ["join"],
    version: "1.0.0",
    role: 3,
    author: "Admin",
    description: "Tham gia nhóm",
    category: "Quản Lý",
    usage: "/joingr [link]",
    cooldowns: 2
};

module.exports.run = async function({ args, event, api }) {
    const { threadId, type } = event;
    if (!args[0]) {
        return api.sendMessage("Lỗi: /joingr https://zalo.me/g/xxx", threadId, type);
    }

    const link = args[0].trim();
    if (!/^https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+$/.test(link)) {
        return api.sendMessage("Link sai!", threadId, type);
    }

    if (typeof api.joinGroupLink !== "function") {
        return api.sendMessage("API không hỗ trợ joinGroupLink. Hãy cập nhật zca-js.", threadId, type);
    }

    try {
        await api.joinGroupLink(link);
        return api.sendMessage(`✅ Đã gửi yêu cầu tham gia nhóm: ${link}`, threadId, type);
    } catch (err) {
        let message = `❌ Không thể tham gia nhóm: ${err?.message || err}`;
        if (err?.code === 240) {
            message = "⚠️ Nhóm yêu cầu duyệt. Đã gửi yêu cầu tham gia, chờ admin phê duyệt.";
        } else if (err?.code === 178) {
            message = "ℹ️ Bạn đã là thành viên của nhóm này.";
        }
        return api.sendMessage(message, threadId, type);
    }
};
