const fs = require("fs");
const path = require("path");
const { ThreadType } = require("zca-js");

module.exports.config = {
    name: "spamgr",
    aliases: ["spamgroup"],
    version: "1.0.0",
    role: 3,
    author: "Admin",
    description: "Tự động join nhóm từ linknhom.txt mỗi 30s và gửi nội dung",
    category: "Quản Lý",
    usage: "/spamgr",
    cooldowns: 5
};

const LINK_FILE = path.join(__dirname, "../../linknhom.txt");
const JOINED_FILE = path.join(__dirname, "../../nhomdathamgia.txt");
const CONTENT_FILE = path.join(__dirname, "../../noidung.txt");
const STATE_FILE = path.join(__dirname, "../spamgr_state.json");
const REPORT_FILE = path.join(__dirname, "../spamgr_report.json");
const JOINED_MAP_FILE = path.join(__dirname, "../nhomdathamgia_map.json");
const LOG_DIR = path.join(__dirname, "../join_logs");
const LOG_FILE = path.join(LOG_DIR, "spamgr.log");

const PROCESS_INTERVAL_MS = 30 * 1000;
const BROADCAST_INTERVAL_MS = 30 * 60 * 1000;
const BROADCAST_CHECK_MS = 10 * 1000;
const BROADCAST_DELAY_MS = 10 * 1000;
const RATE_LIMIT_COOLDOWN_MS = 5 * 60 * 1000;

let workerStarted = false;
let isProcessing = false;
let isBroadcasting = false;
let rateLimitUntil = 0;
let lastRateLimitNoticeAt = 0;

function ensureLogDir() {
    if (!fs.existsSync(LOG_DIR)) fs.mkdirSync(LOG_DIR, { recursive: true });
}

function logError(message) {
    ensureLogDir();
    const timestamp = new Date().toLocaleString("vi-VN");
    const line = `[${timestamp}] ${message}`;
    try {
        fs.appendFileSync(LOG_FILE, line + "\n", "utf-8");
    } catch {
        // Ignore log write errors
    }
    console.error(`[SPAMGR] ${message}`);
}

function delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function isRateLimitError(err) {
    const msg = (err?.message || '').toLowerCase();
    return err?.code === 429 ||
        msg.includes('vượt quá số request') ||
        msg.includes('vuot qua so request') ||
        msg.includes('too many');
}

function isTransientError(err) {
    const msg = (err?.message || "").toLowerCase();
    return err?.code === "UND_ERR_SOCKET" ||
        msg.includes("fetch failed") ||
        msg.includes("socket") ||
        msg.includes("timeout") ||
        msg.includes("network");
}

function isGroupNotFoundError(err) {
    const msg = (err?.message || "").toLowerCase();
    return msg.includes("không tồn tại") ||
        msg.includes("khong ton tai") ||
        msg.includes("not found") ||
        msg.includes("does not exist");
}

function isSendNotAllowedError(err) {
    const msg = (err?.message || "").toLowerCase();
    return msg.includes("chỉ trưởng") ||
        msg.includes("chi truong") ||
        msg.includes("trưởng/phó nhóm") ||
        msg.includes("truong/pho nhom") ||
        msg.includes("bạn không có quyền") ||
        msg.includes("ban khong co quyen") ||
        msg.includes("không có quyền") ||
        msg.includes("khong co quyen") ||
        msg.includes("không thể gửi tin nhắn") ||
        msg.includes("khong the gui tin nhan") ||
        msg.includes("not allowed") ||
        msg.includes("permission") ||
        msg.includes("forbidden");
}

function formatError(err) {
    if (!err) return "unknown";
    const code = err.code ? `code=${err.code}` : "";
    const msg = err.message ? err.message : String(err);
    return code ? `${msg} (${code})` : msg;
}

function loadJoinedMap() {
    if (!fs.existsSync(JOINED_MAP_FILE)) return {};
    try {
        const data = JSON.parse(fs.readFileSync(JOINED_MAP_FILE, "utf-8"));
        return data && typeof data === "object" ? data : {};
    } catch {
        return {};
    }
}

function saveJoinedMap(map) {
    try {
        fs.writeFileSync(JOINED_MAP_FILE, JSON.stringify(map, null, 2), "utf-8");
    } catch (err) {
        logError(`Không thể lưu map groupId: ${err.message}`);
    }
}

async function withRetry(fn, options = {}) {
    const retries = Number.isInteger(options.retries) ? options.retries : 2;
    const baseDelayMs = Number.isInteger(options.baseDelayMs) ? options.baseDelayMs : 3000;

    let lastErr;
    for (let attempt = 0; attempt <= retries; attempt++) {
        try {
            return await fn();
        } catch (err) {
            lastErr = err;
            if (isRateLimitError(err)) {
                break;
            }
            if (attempt >= retries) break;
            if (isTransientError(err)) {
                const backoff = baseDelayMs * Math.pow(2, attempt);
                await delay(backoff);
                continue;
            }
            break;
        }
    }
    throw lastErr;
}

async function sendMessageWithRetry(api, message, threadId, threadType) {
    return withRetry(
        () => api.sendMessage(message, threadId, threadType),
        { retries: 2, baseDelayMs: 3000 }
    );
}

async function leaveGroupWithRetry(api, groupId) {
    return withRetry(
        () => api.leaveGroup(groupId, true),
        { retries: 2, baseDelayMs: 3000 }
    );
}

async function getGroupLinkInfoWithRetry(api, link) {
    return withRetry(
        () => api.getGroupLinkInfo({ link }),
        { retries: 2, baseDelayMs: 2000 }
    );
}

function loadReportThreadId() {
    if (!fs.existsSync(REPORT_FILE)) return null;
    try {
        const data = JSON.parse(fs.readFileSync(REPORT_FILE, "utf-8"));
        return typeof data.threadId === "string" && data.threadId.length > 0 ? data.threadId : null;
    } catch {
        return null;
    }
}

function saveReportThreadId(threadId) {
    try {
        fs.writeFileSync(REPORT_FILE, JSON.stringify({ threadId }, null, 2), "utf-8");
    } catch (err) {
        logError(`Không thể lưu nhóm nhận thông báo: ${err.message}`);
    }
}

async function sendStatus(api, message, replyThreadId, replyType) {
    const reportThreadId = loadReportThreadId();
    const targets = new Set();
    if (replyThreadId) targets.add(replyThreadId);
    if (reportThreadId) targets.add(reportThreadId);

    for (const target of targets) {
        try {
            await sendMessageWithRetry(api, message, target, replyType || ThreadType.Group);
        } catch (err) {
            if (isRateLimitError(err)) {
                rateLimitUntil = Date.now() + RATE_LIMIT_COOLDOWN_MS;
            }
            logError(`Không thể gửi thông báo tới ${target}: ${err?.message || err}`);
        }
    }
}

function triggerRateLimitCooldown() {
    rateLimitUntil = Date.now() + RATE_LIMIT_COOLDOWN_MS;
}

async function waitForRateLimitCooldown(api, notifyThreadId, notifyType) {
    const now = Date.now();
    if (rateLimitUntil <= now) return;
    const waitMs = rateLimitUntil - now;
    if (notifyThreadId && now - lastRateLimitNoticeAt > 60 * 1000) {
        lastRateLimitNoticeAt = now;
        await sendStatus(
            api,
            "⚠️ Gặp giới hạn request, tạm dừng 5 phút rồi tiếp tục.",
            notifyThreadId,
            notifyType
        );
    }
    await delay(waitMs);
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

function appendUnique(filePath, line) {
    const lines = readLines(filePath);
    if (!lines.includes(line)) {
        fs.appendFileSync(filePath, line + "\n", "utf-8");
    }
}

function loadContent() {
    if (!fs.existsSync(CONTENT_FILE)) return null;
    const raw = fs.readFileSync(CONTENT_FILE, "utf-8");
    if (!raw || raw.trim().length === 0) return null;
    return raw;
}

function isValidLink(link) {
    return /^https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+$/.test(link);
}

function loadState() {
    if (!fs.existsSync(STATE_FILE)) return { lastBroadcastAt: 0 };
    try {
        const data = JSON.parse(fs.readFileSync(STATE_FILE, "utf-8"));
        return {
            lastBroadcastAt: typeof data.lastBroadcastAt === "number" ? data.lastBroadcastAt : 0
        };
    } catch {
        return { lastBroadcastAt: 0 };
    }
}

function saveState(state) {
    try {
        fs.writeFileSync(STATE_FILE, JSON.stringify(state, null, 2), "utf-8");
    } catch (err) {
        logError(`Không thể lưu trạng thái: ${err.message}`);
    }
}

async function broadcastToJoined(api, options = {}) {
    const force = options.force === true;
    const notifyThreadId = options.notifyThreadId || null;
    const notifyType = options.notifyType || null;
    const verbose = options.verbose === true;
    const ignoreBusy = options.ignoreBusy === true;
    let leaveOnNoSend = options.leaveOnNoSend === true;

    if (!ignoreBusy && (isBroadcasting || isProcessing)) {
        if (force && notifyThreadId) {
            await sendStatus(api, "⏳ Bot đang bận, vui lòng thử lại sau.", notifyThreadId, notifyType);
        }
        return;
    }

    await waitForRateLimitCooldown(api, notifyThreadId, notifyType);

    const state = loadState();
    const now = Date.now();
    if (!force && now - state.lastBroadcastAt < BROADCAST_INTERVAL_MS) return;

    const content = loadContent();
    if (!content) {
        logError("Không gửi định kỳ: noidung.txt trống hoặc không tồn tại.");
        if (force && notifyThreadId) {
            await sendStatus(api, "❌ noidung.txt trống hoặc không tồn tại.", notifyThreadId, notifyType);
        }
        return;
    }

    const links = readLines(JOINED_FILE);
    if (links.length === 0) {
        if (force && notifyThreadId) {
            await sendStatus(api, "❌ nhomdathamgia.txt trống.", notifyThreadId, notifyType);
        }
        return;
    }

    if (typeof api.getGroupLinkInfo !== "function") {
        logError("API không hỗ trợ getGroupLinkInfo.");
        if (force && notifyThreadId) {
            await sendStatus(api, "API không hỗ trợ getGroupLinkInfo. Hãy cập nhật zca-js.", notifyThreadId, notifyType);
        }
        return;
    }
    if (leaveOnNoSend && typeof api.leaveGroup !== "function") {
        logError("API không hỗ trợ leaveGroup. Bỏ qua rời nhóm.");
        leaveOnNoSend = false;
    }

    isBroadcasting = true;
    state.lastBroadcastAt = now;
    saveState(state);

    let sentCount = 0;
    let failCount = 0;
    let leftCount = 0;
    const remainingLinks = [];
    let didRemoveLinks = false;
    let mapDirty = false;
    const joinedMap = loadJoinedMap();
    const startLabel = force ? "▶️ Bắt đầu gửi 1 vòng" : "⏱️ Bắt đầu gửi định kỳ";
    await sendStatus(api, `${startLabel} tới ${links.length} nhóm.`, notifyThreadId, notifyType);

    for (let i = 0; i < links.length; i++) {
        const link = links[i];
        await waitForRateLimitCooldown(api, notifyThreadId, notifyType);

        if (!isValidLink(link)) {
            logError(`Link không hợp lệ trong nhomdathamgia.txt: ${link}`);
            if (verbose) {
                await sendStatus(api, `❌ Link không hợp lệ: ${link}`, notifyThreadId, notifyType);
            }
            if (!leaveOnNoSend) {
                remainingLinks.push(link);
            } else {
                didRemoveLinks = true;
            }
            continue;
        }

        let retriedAfterCooldown = false;
        while (true) {
            try {
                let groupId = joinedMap[link];
                let groupName = "";
                if (!groupId) {
                    const info = await getGroupLinkInfoWithRetry(api, link);
                    groupId = info?.groupId;
                    groupName = info?.name || "";
                    if (groupId) {
                        joinedMap[link] = groupId;
                        mapDirty = true;
                    }
                }
                if (!groupId) {
                    logError(`Không lấy được groupId từ link: ${link}`);
                    failCount++;
                    if (verbose) {
                        await sendStatus(api, `❌ Không lấy được groupId: ${link}`, notifyThreadId, notifyType);
                    }
                    remainingLinks.push(link);
                } else {
                    try {
                        await sendMessageWithRetry(api, content, groupId, ThreadType.Group);
                        sentCount++;
                        remainingLinks.push(link);
                        if (verbose) {
                            const nameText = groupName ? ` (${groupName})` : "";
                            await sendStatus(api, `✅ Đã gửi tới${nameText}: ${link}`, notifyThreadId, notifyType);
                        }
                    } catch (err) {
                        if (isGroupNotFoundError(err)) {
                            didRemoveLinks = true;
                            delete joinedMap[link];
                            mapDirty = true;
                            if (verbose) {
                                await sendStatus(api, `🗑️ Nhóm không tồn tại, đã xóa: ${link}`, notifyThreadId, notifyType);
                            }
                            break;
                        }
                        if (leaveOnNoSend && isSendNotAllowedError(err)) {
                            try {
                                await leaveGroupWithRetry(api, groupId);
                                leftCount++;
                                didRemoveLinks = true;
                                delete joinedMap[link];
                                mapDirty = true;
                                if (verbose) {
                                    const nameText = groupName ? ` (${groupName})` : "";
                                    await sendStatus(
                                        api,
                                        `🚪 Rời nhóm do không được gửi tin${nameText}: ${link} (${formatError(err)})`,
                                        notifyThreadId,
                                        notifyType
                                    );
                                }
                            } catch (leaveErr) {
                                logError(`Không thể rời nhóm ${link}: ${leaveErr?.message || leaveErr}`);
                                remainingLinks.push(link);
                            }
                        } else {
                            throw err;
                        }
                    }
                }
                break;
            } catch (err) {
                if (isRateLimitError(err) && !retriedAfterCooldown) {
                    triggerRateLimitCooldown();
                    await waitForRateLimitCooldown(api, notifyThreadId, notifyType);
                    retriedAfterCooldown = true;
                    continue;
                }
                if (isGroupNotFoundError(err)) {
                    didRemoveLinks = true;
                    delete joinedMap[link];
                    mapDirty = true;
                    if (verbose) {
                        await sendStatus(api, `🗑️ Nhóm không tồn tại, đã xóa: ${link}`, notifyThreadId, notifyType);
                    }
                } else {
                    logError(`Lỗi gửi định kỳ tới ${link}: ${err?.message || err}`);
                    failCount++;
                    remainingLinks.push(link);
                    if (verbose) {
                        await sendStatus(api, `❌ Gửi thất bại: ${link} (${formatError(err)})`, notifyThreadId, notifyType);
                    }
                }
                break;
            }
        }

        if (i < links.length - 1) {
            await new Promise(resolve => setTimeout(resolve, BROADCAST_DELAY_MS));
        }
    }

    if (leaveOnNoSend && didRemoveLinks) {
        writeLines(JOINED_FILE, remainingLinks);
    }
    if (mapDirty) {
        saveJoinedMap(joinedMap);
    }

    const doneLabel = force ? "✅ Hoàn tất gửi 1 vòng" : "✅ Hoàn tất gửi định kỳ";
    const leftText = leaveOnNoSend ? `, rời nhóm: ${leftCount}` : "";
    await sendStatus(api, `${doneLabel}. Thành công: ${sentCount}, lỗi: ${failCount}${leftText}.`, notifyThreadId, notifyType);
    isBroadcasting = false;
}

async function processNextLink(api, reply) {
    if (isProcessing) return;
    isProcessing = true;
    const chatty = !!reply && reply.silent !== true;
    const skipEmptyBroadcast = !!reply && reply.skipEmptyBroadcast === true;
    const notify = async (message, level = "info") => {
        if (!chatty) return;
        await sendStatus(api, message, reply?.threadId, reply?.type);
    };
    const runWithRateLimitRetry = async (fn) => {
        let retried = false;
        while (true) {
            try {
                return await fn();
            } catch (err) {
                if (isRateLimitError(err) && !retried) {
                    triggerRateLimitCooldown();
                    await waitForRateLimitCooldown(api, reply?.threadId, reply?.type);
                    retried = true;
                    continue;
                }
                throw err;
            }
        }
    };

    try {
        await waitForRateLimitCooldown(api, reply?.threadId, reply?.type);
        if (typeof api.joinGroupLink !== "function") {
            logError("API không hỗ trợ joinGroupLink.");
            await notify("API không hỗ trợ joinGroupLink. Hãy cập nhật zca-js.", "error");
            return;
        }
        if (typeof api.getGroupLinkInfo !== "function") {
            logError("API không hỗ trợ getGroupLinkInfo.");
            await notify("API không hỗ trợ getGroupLinkInfo. Hãy cập nhật zca-js.", "error");
            return;
        }

        const links = readLines(LINK_FILE);
        if (links.length === 0) {
            const isManual = !!reply && reply.silent !== true;
            const verbose = isManual;
            if (isManual) {
                await notify("linknhom.txt trống. Đang gửi nội dung tới các nhóm đã tham gia...", "final");
            }
            if (!skipEmptyBroadcast) {
                await broadcastToJoined(api, {
                    force: isManual,
                    notifyThreadId: reply?.threadId,
                    notifyType: reply?.type,
                    verbose,
                    leaveOnNoSend: true,
                    ignoreBusy: true
                });
            }
            return;
        }

        const link = links[0];
        const remaining = links.slice(1);

        await notify(`🔍 Đang xử lý link: ${link}`, "info");

        if (!isValidLink(link)) {
            logError(`Link không hợp lệ: ${link}`);
            writeLines(LINK_FILE, remaining);
            await notify(`❌ Link nhóm không hợp lệ: ${link}`, "error");
            return;
        }

        const joinedLinks = readLines(JOINED_FILE);
        if (joinedLinks.includes(link)) {
            writeLines(LINK_FILE, remaining);
            await notify(`ℹ️ Đã có trong nhomdathamgia.txt: ${link}`, "final");
            return;
        }

        let groupId = null;
        try {
            const info = await runWithRateLimitRetry(() => getGroupLinkInfoWithRetry(api, link));
            groupId = info?.groupId || null;
            if (groupId) {
                const map = loadJoinedMap();
                map[link] = groupId;
                saveJoinedMap(map);
            }
        } catch (err) {
            if (isGroupNotFoundError(err)) {
                logError(`Nhóm không tồn tại: ${link}`);
                writeLines(LINK_FILE, remaining);
                await notify(`🗑️ Nhóm không tồn tại, đã bỏ qua: ${link} (${formatError(err)})`, "error");
                return;
            }
            logError(`Không lấy được thông tin link ${link}: ${err?.message || err}`);
            writeLines(LINK_FILE, remaining);
            await notify(`❌ Không thể lấy thông tin link: ${link} (${formatError(err)})`, "error");
            return;
        }

        if (!groupId) {
            logError(`Không có groupId từ link: ${link}`);
            writeLines(LINK_FILE, remaining);
            await notify(`❌ Không tìm thấy groupId: ${link}`, "error");
            return;
        }

        let joinedOk = false;
        try {
            await runWithRateLimitRetry(() => api.joinGroupLink(link));
            joinedOk = true;
            await notify(`✅ Đã tham gia nhóm: ${link}`, "info");
        } catch (err) {
            if (isGroupNotFoundError(err)) {
                logError(`Nhóm không tồn tại: ${link}`);
                writeLines(LINK_FILE, remaining);
                await notify(`🗑️ Nhóm không tồn tại, đã bỏ qua: ${link} (${formatError(err)})`, "error");
                return;
            }
            if (err?.code === 178) {
                joinedOk = true;
                await notify(`ℹ️ Đã là thành viên: ${link}`, "info");
            } else if (err?.code === 240) {
                logError(`Nhóm yêu cầu duyệt: ${link}`);
                writeLines(LINK_FILE, remaining);
                appendUnique(JOINED_FILE, link);
                await notify(`⚠️ Nhóm yêu cầu duyệt, chưa thể tham gia: ${link} (${formatError(err)})`, "error");
                return;
            } else {
                logError(`Không thể tham gia nhóm ${link}: ${err?.message || err}`);
                writeLines(LINK_FILE, remaining);
                await notify(`❌ Không thể tham gia nhóm: ${link} (${formatError(err)})`, "error");
                return;
            }
        }

        if (joinedOk) {
            await new Promise(resolve => setTimeout(resolve, 2000));
            const content = loadContent();
            if (!content) {
                logError("noidung.txt trống hoặc không tồn tại.");
                await notify("❌ noidung.txt trống hoặc không tồn tại.", "error");
            } else {
                try {
                    await runWithRateLimitRetry(() => sendMessageWithRetry(api, content, groupId, ThreadType.Group));
                    await notify(`✅ Đã gửi nội dung vào nhóm: ${link}`, "info");
                } catch (err) {
                    logError(`Gửi nội dung thất bại tới ${link}: ${err?.message || err}`);
                    await notify(`❌ Gửi nội dung thất bại: ${link} (${formatError(err)})`, "error");
                }
            }
        }

        writeLines(LINK_FILE, remaining);
        appendUnique(JOINED_FILE, link);

        await notify(`✅ Hoàn tất xử lý link: ${link}`, "final");
    } finally {
        isProcessing = false;
    }
}

module.exports.onLoad = async function ({ api }) {
    if (workerStarted) return;
    workerStarted = true;
    // Auto-start spamgr on boot
    setTimeout(() => {
        broadcastToJoined(api, {
            force: true,
            notifyThreadId: loadReportThreadId(),
            notifyType: ThreadType.Group,
            verbose: true,
            leaveOnNoSend: true,
            ignoreBusy: true
        }).catch(err => {
            logError(`Lỗi khi gửi 1 vòng theo boot: ${err?.message || err}`);
        });
        processNextLink(api, { skipEmptyBroadcast: true }).catch(err => {
            logError(`Lỗi khi xử lý link theo boot: ${err?.message || err}`);
        });
    }, 1000);
    setInterval(() => {
        processNextLink(api, { silent: true });
    }, PROCESS_INTERVAL_MS);
    setInterval(() => {
        broadcastToJoined(api);
    }, BROADCAST_CHECK_MS);
};

module.exports.run = async function ({ event, api }) {
    const { threadId, type } = event;
    saveReportThreadId(threadId);
    broadcastToJoined(api, {
        force: true,
        notifyThreadId: threadId,
        notifyType: type,
        verbose: true,
        leaveOnNoSend: true,
        ignoreBusy: true
    }).catch(err => {
        logError(`Lỗi khi gửi 1 vòng theo lệnh: ${err?.message || err}`);
    });
    processNextLink(api, { threadId, type, skipEmptyBroadcast: true }).catch(err => {
        logError(`Lỗi khi xử lý link theo lệnh: ${err?.message || err}`);
    });
};

