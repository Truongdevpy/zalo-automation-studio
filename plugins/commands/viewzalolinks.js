const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "viewzalolinks",
    aliases: ['viewlinks', 'linklist'],
    version: "1.0.0",
    role: 0, // Mọi người đều dùng được
    author: "Truon",
    description: "Xem danh sách link nhóm Zalo đã lưu",
    category: "Tiện ích",
    usage: "[all|group] - all xem tất cả, group xem của nhóm này",
    cooldowns: 2,
    dependencies: {}
};

module.exports.run = async ({ args, event, api }) => {
    const { threadId, type } = event;

    const linksDir = path.join(__dirname, "../links_storage");
    
    if (!fs.existsSync(linksDir)) {
        return api.sendMessage(
            "❌ Chưa có link nào được lưu!\n" +
            "💡 Hãy gửi link nhóm Zalo để tự động lưu.",
            threadId,
            type
        );
    }

    const viewType = args[0]?.toLowerCase() || "group";

    try {
        if (viewType === "all") {
            // Xem tất cả link
            const globalFilePath = path.join(linksDir, "all_zalo_links.txt");
            
            if (!fs.existsSync(globalFilePath)) {
                return api.sendMessage("❌ Chưa có link nào được lưu!", threadId, type);
            }

            const content = fs.readFileSync(globalFilePath, "utf-8");
            const lines = content.split("\n").filter(line => line.trim());
            const linkLines = lines.filter(line => line.match(/https:\/\/zalo\.me\/g\//));

            return api.sendMessage(
                `📊 TẤT CẢ LINK NHÓM ZALO (Tổng: ${linkLines.length})\n\n` +
                linkLines.slice(0, 50).join("\n") +
                (linkLines.length > 50 ? `\n\n... và ${linkLines.length - 50} link khác\n\n💾 Xem file: links_storage/all_zalo_links.txt` : "\n\n💾 Xem file: links_storage/all_zalo_links.txt"),
                threadId,
                type
            );
        } else {
            // Xem link của nhóm này
            const groupFilePath = path.join(linksDir, `group_${threadId}.txt`);
            
            if (!fs.existsSync(groupFilePath)) {
                return api.sendMessage(
                    "❌ Nhóm này chưa có link nào được lưu!\n" +
                    "💡 Hãy gửi link nhóm Zalo để tự động lưu.",
                    threadId,
                    type
                );
            }

            const content = fs.readFileSync(groupFilePath, "utf-8");
            
            return api.sendMessage(content, threadId, type);
        }

    } catch (err) {
        console.error("Lỗi khi xem link:", err);
        return api.sendMessage(`❌ Có lỗi xảy ra: ${err.message}`, threadId, type);
    }
};
