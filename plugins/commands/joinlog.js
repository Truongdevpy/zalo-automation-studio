const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "joinlog",
    aliases: ['jlog', 'lognjoin'],
    version: "1.0.0",
    role: 2,
    author: "Truon",
    description: "Xem log các nhóm đã join tự động",
    category: "Quản lý",
    usage: "[clear] - clear để xóa log",
    cooldowns: 2,
    dependencies: {}
};

module.exports.run = async ({ args, event, api }) => {
    const { threadId, type } = event;

    const logDir = path.join(__dirname, "../join_logs");
    const logFile = path.join(logDir, "autojoin.log");

    if (args[0]?.toLowerCase() === "clear") {
        if (fs.existsSync(logFile)) {
            fs.unlinkSync(logFile);
            return api.sendMessage("✅ Đã xóa log join nhóm!", threadId, type);
        } else {
            return api.sendMessage("❌ Không có log để xóa!", threadId, type);
        }
    }

    try {
        if (!fs.existsSync(logFile)) {
            return api.sendMessage(
                "❌ Chưa có log nào!\n" +
                "Bot chưa join nhóm nào tự động.",
                threadId,
                type
            );
        }

        const logContent = fs.readFileSync(logFile, "utf-8");
        const lines = logContent.split("\n").filter(line => line.trim());

        const message = 
            `📋 LOG AUTO-JOIN (${lines.length} mục)\n\n` +
            lines.slice(-20).join("\n") +
            (lines.length > 20 ? `\n\n... và ${lines.length - 20} mục cũ hơn` : "") +
            `\n\n🔧 /joinlog clear để xóa log`;

        return api.sendMessage(message, threadId, type);

    } catch (err) {
        console.error("Lỗi xem log join:", err);
        return api.sendMessage(`❌ Lỗi: ${err.message}`, threadId, type);
    }
};
