const fs = require("fs");
const { ThreadType } = require("zca-js");

module.exports.config = {
  name: "autojoinspam",
  aliases: ["ajspam", "joinspam", "autojs"],
  version: "1.1.0",
  role: 3,
  author: "Admin",
  description: "Tu dong tham gia nhom tu linknhom.txt roi gui tin nhan",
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

async function resolveGroupTarget(api, groupLink) {
  if (typeof api.getGroupLinkInfo !== "function") {
    return groupLink;
  }

  try {
    const info = await api.getGroupLinkInfo({ link: groupLink });
    return info?.groupId || groupLink;
  } catch (error) {
    console.warn(`[AUTOJOINSPAM] Khong the lay groupId cho ${groupLink}: ${error.message}`);
    return groupLink;
  }
}

module.exports.run = async ({ event, api }) => {
  const { threadId, type } = event;

  try {
    if (typeof api.joinGroupLink !== "function") {
      return api.sendMessage("❌ API khong ho tro joinGroupLink. Hay cap nhat zca-js.", threadId, type);
    }

    const spamContent = loadContent("noidung.txt");
    if (!spamContent) {
      return api.sendMessage("❌ File noidung.txt trong hoac khong ton tai!", threadId, type);
    }

    const groupLinks = loadContent("linknhom.txt");
    if (!groupLinks) {
      return api.sendMessage("❌ File linknhom.txt trong hoac khong ton tai!", threadId, type);
    }

    const groupLinkList = groupLinks
      .split(/\r?\n/)
      .map(line => line.trim())
      .filter(line => /^https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+$/.test(line));

    if (groupLinkList.length === 0) {
      return api.sendMessage("❌ Khong tim thay link nhom hop le trong linknhom.txt!", threadId, type);
    }

    const linkCount = groupLinkList.length;
    await api.sendMessage(
      `📋 Sap xu ly ${linkCount} nhom\n🔗 Tham gia nhom + gui tin\n⏱️ Delay: 15 giay/nhom`,
      threadId,
      type
    );

    await new Promise(resolve => setTimeout(resolve, 2000));

    let joinedCount = 0;
    let pendingApprovalCount = 0;
    let sentCount = 0;
    let failCount = 0;
    const failDetails = [];

    for (let index = 0; index < groupLinkList.length; index++) {
      const groupLink = groupLinkList[index];

      try {
        try {
          await api.joinGroupLink(groupLink);
          joinedCount++;
          console.log(`[AUTOJOINSPAM] Da tham gia nhom: ${groupLink}`);
        } catch (error) {
          if (error?.code === 178) {
            joinedCount++;
            console.log(`[AUTOJOINSPAM] Da o trong nhom: ${groupLink}`);
          } else if (error?.code === 240) {
            pendingApprovalCount++;
            throw new Error("Nhom yeu cau duyet, chua the gui tin.");
          } else {
            throw new Error(`Khong the tham gia nhom: ${error.message || error}`);
          }
        }

        await new Promise(resolve => setTimeout(resolve, 3000));

        const targetThreadId = await resolveGroupTarget(api, groupLink);
        await api.sendMessage(spamContent, targetThreadId, ThreadType.Group);
        sentCount++;
        console.log(`[AUTOJOINSPAM] Gui thanh cong (${index + 1}/${linkCount}): ${groupLink}`);
      } catch (error) {
        failCount++;
        failDetails.push(`${groupLink.substring(0, 35)}: ${error.message}`);
        console.error(`[AUTOJOINSPAM] Loi (${index + 1}/${linkCount}): ${groupLink} - ${error.message}`);
      }

      if (index < groupLinkList.length - 1) {
        await new Promise(resolve => setTimeout(resolve, 15000));
      }
    }

    let report = `📊 BAO CAO HOAN TAT\n`;
    report += `━━━━━━━━━━━━━━━━━━━━\n`;
    report += `📌 Tong nhom: ${linkCount}\n`;
    report += `🔗 Tham gia/da trong nhom: ${joinedCount}\n`;
    report += `🕒 Cho duyet: ${pendingApprovalCount}\n`;
    report += `✅ Gui thanh cong: ${sentCount}\n`;
    report += `❌ Loi: ${failCount}\n`;
    report += `📝 Noi dung: ${spamContent.length} ky tu\n`;

    if (failDetails.length > 0) {
      report += `━━━━━━━━━━━━━━━━━━━━\n`;
      report += failDetails.slice(0, 3).map(detail => `• ${detail}`).join("\n");
      report += `\n`;
    }

    report += `━━━━━━━━━━━━━━━━━━━━`;
    return api.sendMessage(report, threadId, type);
  } catch (error) {
    console.error("[AUTOJOINSPAM] Error:", error);
    return api.sendMessage(`❌ Loi: ${error.message}`, threadId, type);
  }
};
