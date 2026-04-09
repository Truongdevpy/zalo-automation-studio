const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "addlink",
    aliases: ['addgroup', 'addlinkgroup'],
    version: "1.0.0",
    role: 2, // Admin+
    author: "Truon",
    description: "Thêm link nhóm Zalo vào danh sách",
    category: "Tiện ích",
    usage: "[link] - Thêm 1 hoặc nhiều link",
    cooldowns: 2,
    dependencies: {}
};

module.exports.run = async ({ args, event, api }) => {
    const { threadId, type, data } = event;

    if (args.length === 0) {
        return api.sendMessage(
            "❌ Cách dùng: /addlink <link>\n\n" +
            "Ví dụ:\n" +
            "/addlink https://zalo.me/g/mqhezc750\n\n" +
            "📌 Hoặc gửi tin nhắn chứa link, bot sẽ tự động lưu",
            threadId,
            type
        );
    }

    try {
        const linkFilePath = path.join(__dirname, "../../linknhom.txt");
        const zaloLinkPattern = /https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/g;

        // Tìm link từ arguments hoặc từ nội dung tin nhắn
        let linksToAdd = [];
        const argText = args.join(" ");
        const foundLinks = argText.match(zaloLinkPattern);

        if (foundLinks) {
            linksToAdd = [...new Set(foundLinks)]; // Loại bỏ trùng
        } else {
            return api.sendMessage(
                "❌ Không tìm thấy link hợp lệ!\n\n" +
                "📌 Format: https://zalo.me/g/xxxxx",
                threadId,
                type
            );
        }

        // Đọc link cũ
        let existingLinks = [];
        if (fs.existsSync(linkFilePath)) {
            existingLinks = fs.readFileSync(linkFilePath, "utf-8")
                .split("\n")
                .filter(line => line.match(/https:\/\/zalo\.me\/g\//));
        }

        // Tìm link mới
        const newLinks = linksToAdd.filter(link => !existingLinks.includes(link));

        if (newLinks.length === 0) {
            return api.sendMessage(
                "ℹ️ Link này đã có trong danh sách!\n\n" +
                `🔗 ${linksToAdd[0]}`,
                threadId,
                type
            );
        }

        // Thêm link mới vào file
        const allLinks = [...existingLinks, ...newLinks];
        const uniqueLinks = [...new Set(allLinks)];

        const timestamp = new Date().toLocaleString("vi-VN");
        const fileContent =
            `╔════════════════════════════════════════════╗\n` +
            `║        DANH SÁCH LINK NHÓM ZALO            ║\n` +
            `║        Cập nhật: ${timestamp}              ║\n` +
            `╚════════════════════════════════════════════╝\n\n` +
            uniqueLinks.join("\n");

        fs.writeFileSync(linkFilePath, fileContent, "utf-8");

        return api.sendMessage(
            `✅ Đã thêm thành công!\n\n` +
            `📊 Thống kê:\n` +
            `├─ Link mới: ${newLinks.length}\n` +
            `├─ Tổng cộng: ${uniqueLinks.length}\n` +
            `└─ Vị trí: linknhom.txt\n\n` +
            `🔗 Link vừa thêm:\n${newLinks.join("\n")}`,
            threadId,
            type
        );

    } catch (err) {
        console.error("Lỗi thêm link:", err);
        return api.sendMessage(`❌ Lỗi: ${err.message}`, threadId, type);
    }
};
