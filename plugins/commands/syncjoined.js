const fs = require("fs");
const path = require("path");

module.exports.config = {
    name: "syncjoined",
    aliases: ["syncjoin", "synclinks", "syncjoinedlinks"],
    version: "1.0.0",
    role: 3,
    author: "Admin",
    description: "Lấy link từ tất cả nhóm đã tham gia và lưu vào nhomdathamgia.txt",
    category: "Quản Lý",
    usage: "/syncjoined",
    cooldowns: 5
};

const JOINED_FILE = path.join(__dirname, "../../nhomdathamgia.txt");
const LOG_DIR = path.join(__dirname, "../join_logs");
const LOG_FILE = path.join(LOG_DIR, "syncjoined.log");
const API_DELAY_MS = 500;

function ensureLogDir() {
    if (!fs.existsSync(LOG_DIR)) fs.mkdirSync(LOG_DIR, { recursive: true });
}

function logLine(message) {
    ensureLogDir();
    const timestamp = new Date().toLocaleString("vi-VN");
    const line = `[${timestamp}] ${message}`;
    try {
        fs.appendFileSync(LOG_FILE, line + "\n", "utf-8");
    } catch {
        // Ignore log write errors
    }
    console.error(`[SYNCJOINED] ${message}`);
}

function isValidLink(link) {
    return /^https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+$/.test(link);
}

function readLines(filePath) {
    if (!fs.existsSync(filePath)) return [];
    return fs
        .readFileSync(filePath, "utf-8")
        .split(/\r?\n/)
        .map(line => line.trim())
        .filter(Boolean);
}

function writeLines(filePath, lines) {
    const data = lines.length > 0 ? lines.join("\n") + "\n" : "";
    fs.writeFileSync(filePath, data, "utf-8");
}

module.exports.run = async function ({ event, api }) {
    const { threadId, type } = event;

    if (typeof api.getAllGroups !== "function") {
        return api.sendMessage("API không hỗ trợ getAllGroups. Hãy cập nhật zca-js.", threadId, type);
    }
    if (typeof api.getGroupLinkDetail !== "function") {
        return api.sendMessage("API không hỗ trợ getGroupLinkDetail. Hãy cập nhật zca-js.", threadId, type);
    }

    let groups;
    try {
        groups = await api.getAllGroups();
    } catch (err) {
        logLine(`Không lấy được danh sách nhóm: ${err?.message || err}`);
        return api.sendMessage("❌ Không lấy được danh sách nhóm.", threadId, type);
    }

    const groupIds = Object.keys(groups?.gridVerMap || {});
    if (groupIds.length === 0) {
        return api.sendMessage("❌ Không tìm thấy nhóm nào.", threadId, type);
    }

    const existing = readLines(JOINED_FILE).filter(isValidLink);
    const existingSet = new Set(existing);

    let addedCount = 0;
    let linkCount = 0;
    let missingCount = 0;
    let errorCount = 0;

    for (let i = 0; i < groupIds.length; i++) {
        const groupId = groupIds[i];
        try {
            const detail = await api.getGroupLinkDetail(groupId);
            const link = detail?.link;
            const enabled = detail?.enabled === 1;

            if (enabled && link && isValidLink(link)) {
                linkCount++;
                if (!existingSet.has(link)) {
                    existingSet.add(link);
                    existing.push(link);
                    addedCount++;
                }
            } else {
                missingCount++;
                logLine(`Không có link hợp lệ cho groupId ${groupId} (enabled=${detail?.enabled})`);
            }
        } catch (err) {
            errorCount++;
            logLine(`Lỗi lấy link groupId ${groupId}: ${err?.message || err}`);
        }

        if (i < groupIds.length - 1) {
            await new Promise(resolve => setTimeout(resolve, API_DELAY_MS));
        }
    }

    writeLines(JOINED_FILE, existing);

    const message =
        `✅ Đã đồng bộ link nhóm vào nhomdathamgia.txt\n` +
        `• Tổng nhóm: ${groupIds.length}\n` +
        `• Link lấy được: ${linkCount}\n` +
        `• Link mới thêm: ${addedCount}\n` +
        `• Không có link: ${missingCount}\n` +
        `• Lỗi: ${errorCount}\n` +
        (missingCount || errorCount ? "📄 Chi tiết xem: plugins/join_logs/syncjoined.log" : "");

    return api.sendMessage(message, threadId, type);
};
