const fs = require("fs");
const path = require("path");

module.exports.config = {
    event_type: ["message"],
    name: "autoextractlinks",
    version: "1.0.0",
    author: "Truon",
    description: "Tự động lấy và lưu link nhóm Zalo từ tin nhắn"
};

module.exports.run = async function({ api, event }) {
    const { threadId, data, type } = event;

    // Bỏ qua nếu message từ /spamgr
    if (event._isSpam) {
        return;
    }

    try {
        // Regex để tìm link zalo.me
        const zaloLinkPattern = /https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/g;

        // Kiểm tra xem có link trong tin nhắn không
        if (!data.content || typeof data.content !== "string") {
            return; // Không có nội dung text, skip
        }

        const foundLinks = data.content.match(zaloLinkPattern);
        if (!foundLinks || foundLinks.length === 0) {
            return; // Không tìm thấy link
        }

        // Thư mục lưu file
        const linksDir = path.join(__dirname, "../links_storage");
        if (!fs.existsSync(linksDir)) {
            fs.mkdirSync(linksDir, { recursive: true });
        }

        // File lưu global
        const globalFilePath = path.join(linksDir, "all_zalo_links.txt");
        
        // File lưu theo nhóm
        const groupFilePath = path.join(linksDir, `group_${threadId}.txt`);

        // Lấy thông tin nhóm
        let groupName = "Không xác định";
        try {
            const groupInfo = await api.getGroupInfo(threadId);
            groupName = groupInfo?.gridInfoMap?.[threadId]?.name || "Không xác định";
        } catch (err) {
            // Bỏ qua lỗi
        }

        // Lấy thông tin người gửi
        let senderName = data.dName || "Không rõ";

        // Loại bỏ link trùng
        const uniqueLinks = [...new Set(foundLinks)];

        // === Lưu vào file global ===
        let globalContent = "";
        if (fs.existsSync(globalFilePath)) {
            globalContent = fs.readFileSync(globalFilePath, "utf-8");
        }

        const globalLinks = globalContent
            .split("\n")
            .filter(line => line.match(/https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/))
            .concat(uniqueLinks);

        const uniqueGlobalLinks = [...new Set(globalLinks)];

        const timestamp = new Date().toLocaleString("vi-VN");
        const globalFileContent =
            `╔════════════════════════════════════╗\n` +
            `║   TẤT CẢ LINK NHÓM ZALO             ║\n` +
            `║   Cập nhật: ${timestamp}        ║\n` +
            `╚════════════════════════════════════╝\n\n` +
            uniqueGlobalLinks.map((link, index) => `${index + 1}. ${link}`).join("\n");

        fs.writeFileSync(globalFilePath, globalFileContent, "utf-8");

        // === Lưu vào file theo nhóm ===
        let groupContent = "";
        if (fs.existsSync(groupFilePath)) {
            groupContent = fs.readFileSync(groupFilePath, "utf-8");
        }

        const groupLinks = groupContent
            .split("\n")
            .filter(line => line.match(/^https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+$/))
            .concat(uniqueLinks);

        const uniqueGroupLinks = [...new Set(groupLinks)];

        const groupFileContent =
            `╔════════════════════════════════════╗\n` +
            `║   LINK NHÓM ZALO - ${groupName.substring(0, 20)}        ║\n` +
            `║   Nhóm ID: ${threadId}      ║\n` +
            `║   Cập nhật: ${timestamp}  ║\n` +
            `╚════════════════════════════════════╝\n\n` +
            `📊 Thống kê:\n` +
            `• Tổng link: ${uniqueGroupLinks.length}\n` +
            `• Link mới: ${uniqueLinks.length}\n\n` +
            `📝 Danh sách:\n` +
            uniqueGroupLinks.map((link, index) => `${index + 1}. ${link}`).join("\n") +
            `\n\n📌 Người đăng link gần nhất:\n` +
            `• Tên: ${senderName}\n` +
            `• Thời gian: ${timestamp}`;

        fs.writeFileSync(groupFilePath, groupFileContent, "utf-8");

        // Log ra console
        console.log(`[AUTO-EXTRACT] Lấy ${uniqueLinks.length} link từ ${senderName} trong nhóm "${groupName}"`);

    } catch (err) {
        console.error("Lỗi trong auto-extract-links:", err.message);
    }
};
