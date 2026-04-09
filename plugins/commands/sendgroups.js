const fs = require("fs");
const { ThreadType } = require("zca-js");

module.exports.config = {
  name: "sendgroups",
  aliases: ["guitatca", "spamall", "sendall", "guigroup"],
  version: "6.1.0",
  role: 3,
  author: "Admin",
  description: "Gui tin nhan vao cac nhom tu groups.txt",
  category: "Quan Ly",
  usage: "[khong can tham so]",
  cooldowns: 5,
  dependencies: {}
};

function loadContent(filename) {
  try {
    if (!fs.existsSync(filename)) {
      console.error(`Khong tim thay file ${filename}`);
      return null;
    }

    const content = fs.readFileSync(filename, "utf-8").trim();
    return content.length > 0 ? content : null;
  } catch (error) {
    console.error(`Loi doc file ${filename}: ${error.message}`);
    return null;
  }
}

function parseGroupIds(content) {
  const ids = new Set();

  content.split(/\r?\n/).forEach(line => {
    const trimmedLine = line.trim();
    if (!trimmedLine) {
      return;
    }

    if (/^\d+$/.test(trimmedLine)) {
      ids.add(trimmedLine);
      return;
    }

    const match = trimmedLine.match(/ID:\s*(\d+)/i);
    if (match) {
      ids.add(match[1]);
    }
  });

  return [...ids];
}

module.exports.run = async ({ event, api }) => {
  const { threadId, type } = event;

  try {
    const spamContent = loadContent("noidung.txt");
    if (!spamContent) {
      return api.sendMessage("❌ File noidung.txt trong hoac khong ton tai!", threadId, type);
    }

    const groupIdsContent = loadContent("groups.txt");
    if (!groupIdsContent) {
      return api.sendMessage("❌ File groups.txt trong hoac khong ton tai!", threadId, type);
    }

    const groupIdList = parseGroupIds(groupIdsContent);
    if (groupIdList.length === 0) {
      return api.sendMessage("❌ Khong tim thay ID nhom hop le trong groups.txt!", threadId, type);
    }

    const groupCount = groupIdList.length;
    await api.sendMessage(
      `📋 Sap gui vao ${groupCount} nhom\n📝 Do dai noi dung: ${spamContent.length} ky tu\n⏱️ Delay: 10 giay/nhom`,
      threadId,
      type
    );

    await new Promise(resolve => setTimeout(resolve, 2000));

    let successCount = 0;
    let failCount = 0;
    const failDetails = [];

    for (let index = 0; index < groupIdList.length; index++) {
      const groupId = groupIdList[index];

      try {
        await api.sendMessage(spamContent, groupId, ThreadType.Group);
        successCount++;
        console.log(`[SENDGROUPS] Gui thanh cong (${index + 1}/${groupCount}): ${groupId}`);
      } catch (error) {
        failCount++;
        failDetails.push(`${groupId}: ${error.message}`);
        console.error(`[SENDGROUPS] Loi (${index + 1}/${groupCount}): ${groupId} - ${error.message}`);
      }

      if (index < groupIdList.length - 1) {
        await new Promise(resolve => setTimeout(resolve, 10000));
      }
    }

    let report = `📊 BAO CAO HOAN TAT\n`;
    report += `━━━━━━━━━━━━━━━━\n`;
    report += `📌 Tong nhom: ${groupCount}\n`;
    report += `✅ Gui thanh cong: ${successCount}\n`;
    report += `❌ Loi: ${failCount}\n`;
    report += `📝 Noi dung: ${spamContent.length} ky tu\n`;

    if (failDetails.length > 0) {
      report += `━━━━━━━━━━━━━━━━\n`;
      report += failDetails.slice(0, 3).map(detail => `• ${detail}`).join("\n");
      report += `\n`;
    }

    report += `━━━━━━━━━━━━━━━━`;
    return api.sendMessage(report, threadId, type);
  } catch (error) {
    console.error("[SENDGROUPS] Error:", error);
    return api.sendMessage(`❌ Loi: ${error.message}`, threadId, type);
  }
};
