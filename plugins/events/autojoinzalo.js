const fs = require("fs");
const path = require("path");
const logger = require("../../utils/logger");

module.exports.config = {
  event_type: ["message"],
  name: "autojoinzalo",
  version: "1.1.0",
  author: "Truon",
  description: "Tu dong luu link nhom Zalo tu tin nhan"
};

function appendLog(logFile, message) {
  fs.appendFileSync(logFile, message + "\n", "utf-8");
}

module.exports.run = async function ({ event }) {
  if (event._isSpam) {
    return;
  }

  try {
    const configPath = path.join(__dirname, "../autojoin_config.json");
    let config = { enabled: true };

    if (fs.existsSync(configPath)) {
      config = JSON.parse(fs.readFileSync(configPath, "utf-8"));
    }

    if (!config.enabled) {
      return;
    }

    const content = event?.data?.content;
    if (typeof content !== "string") {
      return;
    }

    const zaloLinkPattern = /https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+/g;
    const matches = content.match(zaloLinkPattern);
    if (!matches || matches.length === 0) {
      return;
    }

    const linkFilePath = path.join(__dirname, "../../linknhom.txt");
    const logDir = path.join(__dirname, "../join_logs");
    const logFile = path.join(logDir, "autojoin.log");

    if (!fs.existsSync(logDir)) {
      fs.mkdirSync(logDir, { recursive: true });
    }

    const existingLinks = new Set(
      fs.existsSync(linkFilePath)
        ? fs.readFileSync(linkFilePath, "utf-8")
            .split(/\r?\n/)
            .map(line => line.trim())
            .filter(line => line.startsWith("https://zalo.me/g/"))
        : []
    );

    let savedCount = 0;
    let duplicateCount = 0;

    for (const fullLink of matches) {
      const timestamp = new Date().toLocaleString("vi-VN");

      try {
        if (existingLinks.has(fullLink)) {
          duplicateCount++;
          appendLog(logFile, `[${timestamp}] DUPLICATE: ${fullLink}`);
          continue;
        }

        fs.appendFileSync(linkFilePath, fullLink + "\n", "utf-8");
        existingLinks.add(fullLink);
        savedCount++;
        appendLog(logFile, `[${timestamp}] SAVE: ${fullLink}`);
      } catch (error) {
        appendLog(logFile, `[${timestamp}] ERROR: ${fullLink} - ${error.message}`);
      }
    }

    logger.log(`[AUTOJOINZALO] Da luu ${savedCount} link, bo qua ${duplicateCount} link trung`, "info");
  } catch (error) {
    logger.log(`[AUTOJOINZALO] ${error?.stack || error?.message || error}`, "error");
  }
};
