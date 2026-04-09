const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "removelink",
    aliases: ['rmlink', 'dellink'],
    version: "1.0.0",
    role: 2, // Admin+
    author: "Truon",
    description: "Xóa link nhóm Zalo khỏi danh sách",
    category: "Tiện ích",
    usage: "[link hoặc số thứ tự] - Xóa link",
    cooldowns: 2,
    dependencies: {}
};

module.exports.run = async ({ args, event, api }) => {
    const { threadId, type } = event;

    if (args.length === 0) {
        return api.sendMessage(
            "❌ Cách dùng: /removelink <link hoặc số thứ tự>\n\n" +
            "Ví dụ:\n" +
            "/removelink https://zalo.me/g/mqhezc750\n" +
            "/removelink 1\n\n" +
            "💡 Dùng /linkgroups để xem danh sách & số thứ tự",
            threadId,
            type
        );
    }

    try {
        const linkFilePath = path.join(__dirname, "../../linknhom.txt");

        if (!fs.existsSync(linkFilePath)) {
            return api.sendMessage("❌ Chưa có link nào để xóa!", threadId, type);
        }

        const content = fs.readFileSync(linkFilePath, "utf-8");
        let links = content
            .split("\n")
            .filter(line => line.match(/https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/));

        if (links.length === 0) {
            return api.sendMessage("❌ Không tìm thấy link hợp lệ!", threadId, type);
        }

        const searchText = args.join(" ");
        let linkToRemove = null;

        // Nếu là số thứ tự
        if (!isNaN(searchText)) {
            const index = parseInt(searchText) - 1;
            if (index >= 0 && index < links.length) {
                linkToRemove = links[index];
            } else {
                return api.sendMessage(
                    `❌ Số thứ tự không hợp lệ! (1-${links.length})`,
                    threadId,
                    type
                );
            }
        } else {
            // Tìm link trực tiếp
            linkToRemove = links.find(link => link.includes(searchText));
        }

        if (!linkToRemove) {
            return api.sendMessage(
                "❌ Không tìm thấy link này!\n\n" +
                "💡 Dùng /linkgroups để xem danh sách",
                threadId,
                type
            );
        }

        // Xóa link
        links = links.filter(link => link !== linkToRemove);

        // Lưu lại file
        const timestamp = new Date().toLocaleString("vi-VN");
        const fileContent =
            `╔════════════════════════════════════════════╗\n` +
            `║        DANH SÁCH LINK NHÓM ZALO            ║\n` +
            `║        Cập nhật: ${timestamp}              ║\n` +
            `╚════════════════════════════════════════════╝\n\n` +
            (links.length > 0 ? links.join("\n") : "");

        fs.writeFileSync(linkFilePath, fileContent, "utf-8");

        return api.sendMessage(
            `✅ Đã xóa thành công!\n\n` +
            `🔗 Link bị xóa:\n${linkToRemove}\n\n` +
            `📊 Còn lại: ${links.length} link`,
            threadId,
            type
        );

    } catch (err) {
        console.error("Lỗi xóa link:", err);
        return api.sendMessage(`❌ Lỗi: ${err.message}`, threadId, type);
    }
};
