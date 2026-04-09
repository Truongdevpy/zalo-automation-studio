const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "exportzalolinks",
    aliases: ['exportlinks', 'export'],
    version: "1.0.0",
    role: 2, // Chỉ admin trở lên
    author: "Truon",
    description: "Xuất tất cả link nhóm Zalo ra file CSV",
    category: "Tiện ích",
    usage: "[format] - format: csv, txt, json",
    cooldowns: 3,
    dependencies: {}
};

module.exports.run = async ({ args, event, api }) => {
    const { threadId, type } = event;

    const linksDir = path.join(__dirname, "../links_storage");
    
    if (!fs.existsSync(linksDir)) {
        return api.sendMessage("❌ Chưa có link nào để xuất!", threadId, type);
    }

    const format = args[0]?.toLowerCase() || "csv";
    const globalFilePath = path.join(linksDir, "all_zalo_links.txt");

    if (!fs.existsSync(globalFilePath)) {
        return api.sendMessage("❌ Chưa có link nào để xuất!", threadId, type);
    }

    try {
        const content = fs.readFileSync(globalFilePath, "utf-8");
        const allLines = content.split("\n");
        const links = allLines.filter(line => line.match(/https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/));

        let exportContent = "";
        let fileName = "";

        if (format === "csv") {
            fileName = `zalo_links_${new Date().getTime()}.csv`;
            exportContent = "STT,Link Nhóm Zalo,Ngày Lưu\n";
            exportContent += links
                .map((link, index) => `${index + 1},"${link}","${new Date().toLocaleString("vi-VN")}"`)
                .join("\n");
        } else if (format === "json") {
            fileName = `zalo_links_${new Date().getTime()}.json`;
            exportContent = JSON.stringify(
                {
                    total: links.length,
                    exportDate: new Date().toLocaleString("vi-VN"),
                    links: links
                },
                null,
                2
            );
        } else {
            fileName = `zalo_links_${new Date().getTime()}.txt`;
            exportContent =
                `╔════════════════════════════════════╗\n` +
                `║   DANH SÁCH LINK NHÓM ZALO         ║\n` +
                `║   Xuất lúc: ${new Date().toLocaleString("vi-VN")}  ║\n` +
                `║   Tổng link: ${links.length}                    ║\n` +
                `╚════════════════════════════════════╝\n\n` +
                links.map((link, index) => `${index + 1}. ${link}`).join("\n");
        }

        const exportPath = path.join(linksDir, fileName);
        fs.writeFileSync(exportPath, exportContent, "utf-8");

        return api.sendMessage(
            `✅ Xuất thành công!\n\n` +
            `📊 Thông tin:\n` +
            `├─ Định dạng: ${format.toUpperCase()}\n` +
            `├─ Tổng link: ${links.length}\n` +
            `├─ Tên file: ${fileName}\n` +
            `└─ Vị trí: links_storage/${fileName}\n\n` +
            `💡 Bạn có thể tải file này để quản lý tập trung!`,
            threadId,
            type
        );

    } catch (err) {
        console.error("Lỗi khi xuất link:", err);
        return api.sendMessage(`❌ Có lỗi xảy ra: ${err.message}`, threadId, type);
    }
};
