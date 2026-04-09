const fs = require("fs");
const path = require("path");
const { db } = require("../../utils/db");

module.exports.config = {
    name: "listgroups",
    aliases: ["groups", "getgroups", "dsnh"],
    version: "1.0.0",
    role: 0,
    author: "Admin",
    description: "Lấy danh sách tất cả các nhóm đã tham gia",
    category: "Quản Lý",
    usage: "[không cần tham số]",
    cooldowns: 5,
    dependencies: {}
};

module.exports.run = async ({ args, event, api, Threads }) => {
    const { threadId, type } = event;

    try {
        // Lấy tất cả nhóm từ database
        let groups = [];
        try {
            const rows = db.prepare('SELECT * FROM Threads').all();
            
            if (!rows || rows.length === 0) {
                return api.sendMessage(" Không tìm thấy nhóm nào trong database", threadId, type);
            }

            groups = rows.map(row => ({
                threadId: row.threadId,
                data: JSON.parse(row.data || '{}')
            }));

            console.log(`[LISTGROUPS] Tìm thấy ${groups.length} nhóm trong database`);
        } catch (err) {
            console.error("[LISTGROUPS] Error:", err);
            return api.sendMessage(` Lỗi lấy danh sách nhóm: ${err.message}`, threadId, type);
        }

        if (groups.length === 0) {
            return api.sendMessage(" Không tìm thấy nhóm nào", threadId, type);
        }

        // Tạo danh sách nhóm
        let groupList = ` DANH SÁCH CÁC NHÓM ĐÃ THAM GIA\n━━━━━━━━━━━━━━━━━━━━\n\n`;
        
        groups.forEach((group, index) => {
            const groupId = group.threadId;
            
            groupList += `${index + 1}. ID: ${groupId}\n\n`;
        });

        groupList += `━━━━━━━━━━━━━━━━━━━━\n`;
        groupList += ` Tổng cộng: ${groups.length} nhóm`;

        // Lưu danh sách vào file groups.txt
        const groupsFilePath = path.join(__dirname, "../../groups.txt");
        fs.writeFileSync(groupsFilePath, groupList, "utf-8");
        console.log(`[LISTGROUPS] Đã lưu danh sách vào file ${groupsFilePath}`);

        // Nếu danh sách quá dài, chia thành nhiều message
        if (groupList.length > 4000) {
            const messages = [];
            let currentMessage = ` DANH SÁCH CÁC NHÓM ĐÃ THAM GIA\n━━━━━━━━━━━━━━━━━━━━\n\n`;
            
            groups.forEach((group, index) => {
                const groupId = group.threadId;
                const groupInfo = `${index + 1}. ${groupId}\n`;
                
                if ((currentMessage + groupInfo).length > 4000) {
                    messages.push(currentMessage);
                    currentMessage = groupInfo;
                } else {
                    currentMessage += groupInfo;
                }
            });
            
            if (currentMessage) {
                messages.push(currentMessage + `\n━━━━━━━━━━━━━━━━━━━━\n Tổng cộng: ${groups.length} nhóm`);
            }

            // Gửi từng message
            for (let msg of messages) {
                await api.sendMessage(msg, threadId, type);
                await new Promise(resolve => setTimeout(resolve, 500));
            }
        } else {
            api.sendMessage(groupList, threadId, type);
        }

        console.log(`[LISTGROUPS] Lấy danh sách ${groups.length} nhóm thành công`);

    } catch (err) {
        console.error("[LISTGROUPS] Error:", err);
        api.sendMessage(` Lỗi: ${err.message}`, threadId, type);
    }
};
