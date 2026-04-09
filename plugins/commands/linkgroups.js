const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "linkgroups",
    aliases: ['linkgroups', 'zalogroups', 'viewlink'],
    version: "1.0.0",
    role: 0, // Mọi người đều dùng được
    author: "Truon",
    description: "Xem danh sách link nhóm Zalo đã lưu",
    category: "Tiện ích",
    usage: "[clear] - clear để xóa tất cả",
    cooldowns: 2,
    dependencies: {}
};

module.exports.run = async ({ args, event, api }) => {
    const { threadId, type } = event;

    const linkFilePath = path.join(__dirname, "../../linknhom.txt");

    if (args[0]?.toLowerCase() === "clear") {
        if (fs.existsSync(linkFilePath)) {
            fs.unlinkSync(linkFilePath);
            return api.sendMessage(
                "✅ Đã xóa tất cả link nhóm!\n\n" +
                "⚠️ Không thể phục hồi sau khi xóa!",
                threadId,
                type
            );
        } else {
            return api.sendMessage("❌ Không có link để xóa!", threadId, type);
        }
    }

    try {
        if (!fs.existsSync(linkFilePath)) {
            return api.sendMessage(
                "❌ Chưa có link nào được lưu!\n\n" +
                "💡 Gửi link nhóm Zalo để tự động lưu:\n" +
                "https://zalo.me/g/xxxxx",
                threadId,
                type
            );
        }

        const content = fs.readFileSync(linkFilePath, "utf-8");
        const links = content
            .split("\n")
            .filter(line => line.match(/https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/));

        if (links.length === 0) {
            return api.sendMessage("❌ Không tìm thấy link hợp lệ!", threadId, type);
        }

        const message =
            `📋 DANH SÁCH LINK NHÓM ZALO\n\n` +
            `📊 Tổng: ${links.length} nhóm\n\n` +
            `${links.map((link, i) => `${i + 1}. ${link}`).join("\n")}` +
            `\n\n💡 /linkgroups clear để xóa tất cả`;

        return api.sendMessage(message, threadId, type);

    } catch (err) {
        console.error("Lỗi xem link:", err);
        return api.sendMessage(`❌ Lỗi: ${err.message}`, threadId, type);
    }
};
