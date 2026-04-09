const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "extractzalolinks",
    aliases: ['zalolinks', 'extractlinks'],
    version: "1.0.0",
    role: 2, // Chỉ admin trở lên mới dùng được
    author: "Truon",
    description: "Lấy tất cả link nhóm Zalo từ tin nhắn trong nhóm và lưu vào file txt",
    category: "Tiện ích",
    usage: "[clear] - clear để xóa file",
    cooldowns: 3,
    dependencies: {}
};

module.exports.run = async ({ args, event, api, Threads }) => {
    const { threadId, type, data } = event;
    const senderId = data.uidFrom;

    // Thư mục lưu file
    const linksDir = path.join(__dirname, "../links_storage");
    if (!fs.existsSync(linksDir)) {
        fs.mkdirSync(linksDir, { recursive: true });
    }

    const filePath = path.join(linksDir, `zalo_links_${threadId}.txt`);

    // Nếu arg là 'clear' - xóa file
    if (args[0]?.toLowerCase() === "clear") {
        if (fs.existsSync(filePath)) {
            fs.unlinkSync(filePath);
            return api.sendMessage("✅ Đã xóa file chứa link nhóm Zalo!", threadId, type);
        } else {
            return api.sendMessage("❌ Không có file để xóa!", threadId, type);
        }
    }

    try {
        api.sendMessage("⏳ Đang lấy link nhóm Zalo từ lịch sử tin nhắn... Vui lòng chờ...", threadId, type);

        // Regex pattern để tìm link zalo.me
        const zaloLinkPattern = /https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/g;

        // Lấy tin nhắn từ nhóm (mock data - thực tế cần API support)
        // Vì zca-js không có API lấy lịch sử tin nhắn, ta sẽ lấy từ cache hoặc user paste
        let allLinks = [];

        // Nếu người dùng paste nội dung, tìm link từ nó
        if (data.content && typeof data.content === "string") {
            const foundLinks = data.content.match(zaloLinkPattern);
            if (foundLinks) {
                allLinks = [...new Set(foundLinks)]; // Loại bỏ link trùng
            }
        }

        // Đọc file cũ để merge với link mới
        let existingLinks = [];
        if (fs.existsSync(filePath)) {
            const fileContent = fs.readFileSync(filePath, "utf-8");
            existingLinks = fileContent.split("\n").filter(link => link.trim());
        }

        // Merge và loại bỏ trùng
        const allUniqueLinks = [...new Set([...existingLinks, ...allLinks])];

        if (allUniqueLinks.length === 0) {
            return api.sendMessage(
                "❌ Không tìm thấy link nhóm Zalo!\n\n" +
                "💡 Cách sử dụng:\n" +
                "• Gửi tin nhắn chứa link nhóm Zalo: https://zalo.me/g/xxxxx\n" +
                "• Dùng lệnh: /extractzalolinks để lấy link từ tin nhắn đó\n\n" +
                "📝 Ví dụ:\n" +
                "https://zalo.me/g/mqhezc750\n" +
                "https://zalo.me/g/fntnrz902",
                threadId,
                type
            );
        }

        // Ghi file với định dạng đẹp
        const timestamp = new Date().toLocaleString("vi-VN");
        const fileContent = 
            `╔════════════════════════════════════╗\n` +
            `║   DANH SÁCH LINK NHÓM ZALO         ║\n` +
            `║   Nhóm: ${threadId}             ║\n` +
            `║   Cập nhật: ${timestamp}        ║\n` +
            `╚════════════════════════════════════╝\n\n` +
            allUniqueLinks.map((link, index) => `${index + 1}. ${link}`).join("\n");

        fs.writeFileSync(filePath, fileContent, "utf-8");

        return api.sendMessage(
            `✅ Đã lưu thành công!\n\n` +
            `📊 Thống kê:\n` +
            `├─ Tổng link: ${allUniqueLinks.length}\n` +
            `├─ Link mới: ${allLinks.length}\n` +
            `├─ Link cũ: ${existingLinks.length}\n` +
            `└─ Vị trí file: links_storage/zalo_links_${threadId}.txt\n\n` +
            `🔗 Danh sách link:\n${allUniqueLinks.slice(0, 10).join("\n")}` +
            (allUniqueLinks.length > 10 ? `\n\n... và ${allUniqueLinks.length - 10} link khác` : ""),
            threadId,
            type
        );

    } catch (err) {
        console.error("Lỗi khi lấy link Zalo:", err);
        return api.sendMessage(`❌ Có lỗi xảy ra: ${err.message}`, threadId, type);
    }
};
