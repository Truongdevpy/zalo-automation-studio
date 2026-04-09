const chalk = require("chalk");
const moment = require("moment-timezone");

const GROUP_CACHE_TTL_MS = 10 * 60 * 1000;
const groupNameCache = new Map();
const pendingGroupFetch = new Set();

module.exports.config = {
    event_type: ["message"],
    name: "log",
    version: "1.0.1",
    author: "ShinTHL09",
    description: "Log tin nhắn lên console",
    dependencies: {
        "moment-timezone": "",
        "chalk": ""
    }
};

function getCachedGroupName(threadId) {
    const entry = groupNameCache.get(threadId);
    if (!entry) return null;
    if (Date.now() - entry.ts > GROUP_CACHE_TTL_MS) {
        groupNameCache.delete(threadId);
        return null;
    }
    return entry.name;
}

async function refreshGroupName(api, threadId) {
    if (pendingGroupFetch.has(threadId)) return;
    pendingGroupFetch.add(threadId);
    try {
        const groupInfo = await api.getGroupInfo(threadId);
        const name = groupInfo?.gridInfoMap?.[threadId]?.name;
        if (name) {
            groupNameCache.set(threadId, { name, ts: Date.now() });
        }
    } catch {
        // ignore fetch errors to avoid slowing down log
    } finally {
        pendingGroupFetch.delete(threadId);
    }
}

module.exports.run = async function({ api, event }) {
    const { threadId, data, type } = event;
    const time = moment.tz("Asia/Ho_Chi_Minh").format("D/MM/YYYY HH:mm:ss");

    const senderName = data.dName || "Không rõ";
    let content;

    if (typeof data.content === "string") {
        content = data.content;
    } else if (typeof data.content?.title === "string") {
        content = data.content.title;
    } else {
        content = "[Không phải tin nhắn văn bản]";
    }

    let message;

    if (type == 0) {
        message = chalk.yellow(`
┏━━━━━━━━━━━━━━━━━━━━━━━━━━┓
 Tin nhắn riêng từ: ${senderName}
 Người dùng: ${senderName}
 Nội dung: ${content}
 Thời gian: ${time}
┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛`);
    } else {
        let groupName = getCachedGroupName(threadId);
        if (!groupName) {
            groupName = `ID: ${threadId}`;
            refreshGroupName(api, threadId);
        }

        message = chalk.green(`
┏━━━━━━━━━━━━━━━━━━━━━━━━━━┓
Nhóm: ${groupName}
 Người dùng: ${senderName}
 Nội dung: ${content}
 Thời gian: ${time}
┗━━━━━━━━━━━━━━━━━━━━━━━━━━┛`);
    }

    console.log(message);
};
