const logger = require("../../utils/logger");
const Users = require("../controller/controllerUsers");
const Threads = require("../controller/controllerThreads");
const { ThreadType } = require("zca-js");

function buildReplyData(event = {}) {
  const data = event?.data || {};
  return {
    content: data.content,
    msgType: data.msgType,
    propertyExt: data.propertyExt,
    uidFrom: data.uidFrom,
    msgId: data.msgId,
    cliMsgId: data.cliMsgId,
    ts: data.ts,
    ttl: data.ttl
  };
}

function isUserThread(type) {
  return type === ThreadType.User || type === 0;
}

function isGroupThread(type) {
  return type === ThreadType.Group || type === 1;
}

function hasCommandPermission(requiredRole, { isBotAdmin, isSupport }) {
  if (requiredRole <= 0) return true;
  if (requiredRole === 1) return isSupport || isBotAdmin;
  return isBotAdmin;
}

async function handleCommand(messageText, event = null, api = null, threadInfo = null, prefix = null) {
  const config = global.config || {};

  if (!messageText || typeof messageText !== "string" || !event?.data) {
    return;
  }

  const threadId = event.threadId;
  const type = event.type;
  const userId = String(event.data.uidFrom || "");
  const normalizedPrefix = typeof prefix === "string" && prefix.length > 0
    ? prefix
    : (config.prefix || "/");
  const currentThreadInfo = threadInfo && typeof threadInfo === "object" ? threadInfo : {};

  if (isUserThread(type) && config.allow_private_command === false) {
    return;
  }

  const rawBody = messageText.startsWith(normalizedPrefix)
    ? messageText.slice(normalizedPrefix.length).trim()
    : messageText.trim();

  if (!rawBody) {
    return;
  }

  const args = rawBody.split(/\s+/);
  const commandName = args.shift().toLowerCase();

  let command = global.client.commands.get(commandName);
  if (!command) {
    for (const [, cmd] of global.client.commands) {
      if (
        Array.isArray(cmd.config.aliases) &&
        cmd.config.aliases.some(alias => String(alias).toLowerCase() === commandName)
      ) {
        command = cmd;
        break;
      }
    }
  }

  if (!command) {
    if (api && threadId && typeof type !== "undefined") {
      await api.sendMessage({
        msg: "⚠️ Lệnh không tồn tại!",
        ttl: 20000
      }, threadId, type);
    }
    return;
  }

  const requiredRole = Number(command.config.role) || 0;
  const isBotAdmin = global.users?.admin?.includes(userId);
  const isSupport = global.users?.support?.includes(userId);
  let isGroupAdmin = false;

  if (isGroupThread(type)) {
    if (currentThreadInfo.box_only) {
      try {
        const info = await api.getGroupInfo(threadId);
        const groupInfo = info?.gridInfoMap?.[threadId] || {};
        const creatorId = String(groupInfo.creatorId || "");
        const adminIds = Array.isArray(groupInfo.adminIds) ? groupInfo.adminIds.map(String) : [];

        isGroupAdmin = creatorId === userId || adminIds.includes(userId);
      } catch (error) {
        logger.log(`[COMMAND:${commandName}] Khong the lay thong tin nhom ${threadId}: ${error.message}`, "warn");
      }
    }

    if (currentThreadInfo.admin_only && !isBotAdmin) {
      return api.sendMessage({
        msg: "❌ Nhóm đã bật chế độ chỉ admin bot dùng được lệnh.",
        ttl: 30000
      }, threadId, type);
    }

    if (currentThreadInfo.support_only && !isSupport && !isBotAdmin) {
      return api.sendMessage({
        msg: "❌ Nhóm đã bật chế độ chỉ support bot hoặc admin bot dùng được lệnh.",
        ttl: 30000
      }, threadId, type);
    }

    if (currentThreadInfo.box_only && !isGroupAdmin && !isBotAdmin) {
      return api.sendMessage({
        msg: "❌ Nhóm đã bật chế độ chỉ trưởng nhóm hoặc phó nhóm dùng được lệnh.",
        ttl: 30000
      }, threadId, type);
    }
  }

  if (!hasCommandPermission(requiredRole, { isBotAdmin, isSupport })) {
    return api.sendMessage({
      msg: "🚫 Bạn không có quyền sử dụng lệnh này.",
      ttl: 30000
    }, threadId, type);
  }

  const cooldownMs = (Number(command.config.cooldowns) || 0) * 1000;

  if (!global.client.cooldowns.has(commandName)) {
    global.client.cooldowns.set(commandName, new Map());
  }

  const cooldownMap = global.client.cooldowns.get(commandName);
  const cooldownKey = userId || "unknown";
  const lastUsed = cooldownMap.get(cooldownKey);

  if (lastUsed && Date.now() - lastUsed < cooldownMs) {
    const timeLeft = ((cooldownMs - (Date.now() - lastUsed)) / 1000).toFixed(1);
    return api.sendMessage({
      msg: `⏳ Vui lòng chờ ${timeLeft}s để dùng lại lệnh '${commandName}'`,
      ttl: 15000
    }, threadId, type);
  }

  cooldownMap.set(cooldownKey, Date.now());

  try {
    await Promise.resolve(
      command.run({
        args,
        event,
        api,
        Users,
        Threads,
        replyData: buildReplyData(event)
      })
    );
  } catch (error) {
    logger.log(
      `[COMMAND:${commandName}] thread=${threadId} user=${userId || "unknown"} ${error?.stack || error?.message || error}`,
      "error"
    );
    return api.sendMessage({
      msg: "❌ Đã xảy ra lỗi khi xử lý lệnh!",
      ttl: 30000
    }, threadId, type);
  }
}

module.exports = handleCommand;
