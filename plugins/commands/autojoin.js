const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "autojoin",
    aliases: ['aj', 'ajoin'],
    version: "1.0.0",
    role: 2, // Chỉ admin
    author: "Truon",
    description: "Quản lý chế độ auto-join nhóm Zalo",
    category: "Quản lý",
    usage: "[on/off/setnoidung] - Bật/tắt auto-join hoặc set nội dung",
    cooldowns: 2,
    dependencies: {}
};

module.exports.run = async ({ args, event, api }) => {
    const { threadId, type } = event;

    const configPath = path.join(__dirname, "../autojoin_config.json");
    const noidungPath = path.join(__dirname, "../../noidung.txt");

    let config = { enabled: true };
    if (fs.existsSync(configPath)) {
        config = JSON.parse(fs.readFileSync(configPath, "utf-8"));
    }

    const action = args[0]?.toLowerCase() || "status";

    try {
        if (action === "on") {
            config.enabled = true;
            fs.writeFileSync(configPath, JSON.stringify(config, null, 2), "utf-8");
            return api.sendMessage(
                "✅ Đã bật chế độ Auto-Join!\n" +
                "Bot sẽ tự động join nhóm khi thấy link zalo.me/g/xxxxx",
                threadId,
                type
            );
        }

        if (action === "off") {
            config.enabled = false;
            fs.writeFileSync(configPath, JSON.stringify(config, null, 2), "utf-8");
            return api.sendMessage(
                "❌ Đã tắt chế độ Auto-Join!\n" +
                "Bot sẽ không tự động join nhóm nữa",
                threadId,
                type
            );
        }

        if (action === "setnoidung") {
            if (args.length < 2) {
                return api.sendMessage(
                    "❌ Cách dùng: /autojoin setnoidung <nội dung>\n\n" +
                    "Ví dụ: /autojoin setnoidung Xin chào mọi người!",
                    threadId,
                    type
                );
            }

            const newContent = args.slice(1).join(" ");
            fs.writeFileSync(noidungPath, newContent, "utf-8");

            return api.sendMessage(
                "✅ Đã cập nhật nội dung tin nhắn!\n\n" +
                `📝 Nội dung mới:\n${newContent}`,
                threadId,
                type
            );
        }

        if (action === "view") {
            let content = "Không có nội dung";
            if (fs.existsSync(noidungPath)) {
                content = fs.readFileSync(noidungPath, "utf-8");
            }

            return api.sendMessage(
                `📋 NỘI DUNG TIN NHẮN HIỆN TẠI:\n\n${content}\n\n` +
                `🔧 Để thay đổi:\n/autojoin setnoidung <nội dung mới>`,
                threadId,
                type
            );
        }

        // Mặc định: hiển thị status
        const statusText = config.enabled ? "✅ BẬT" : "❌ TẮT";
        let currentContent = "Không có nội dung";
        if (fs.existsSync(noidungPath)) {
            currentContent = fs.readFileSync(noidungPath, "utf-8");
        }

        return api.sendMessage(
            `⚙️ TRẠNG THÁI AUTO-JOIN:\n\n` +
            `Trạng thái: ${statusText}\n\n` +
            `📝 Nội dung gửi khi join:\n${currentContent}\n\n` +
            `🔧 Các lệnh:\n` +
            `• /autojoin on - Bật auto-join\n` +
            `• /autojoin off - Tắt auto-join\n` +
            `• /autojoin view - Xem nội dung\n` +
            `• /autojoin setnoidung <text> - Đặt nội dung mới`,
            threadId,
            type
        );

    } catch (err) {
        console.error("Lỗi auto-join config:", err);
        return api.sendMessage(`❌ Lỗi: ${err.message}`, threadId, type);
    }
};
