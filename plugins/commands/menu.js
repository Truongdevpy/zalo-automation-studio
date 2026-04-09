const moment = require("moment-timezone");
const stringSimilarity = require("string-similarity");

module.exports.config = {
  name: "menu",
  aliases: ["help"],
  version: "1.0.0",
  role: 0,
  author: "July",
  description: "Xem danh sach lenh va thong tin",
  category: "Tien ich",
  usage: "[ten lenh/all]",
  cooldowns: 2,
  dependencies: {
    "string-similarity": "",
    "moment-timezone": ""
  }
};

function getDayVN() {
  const days = {
    Sunday: "Chu Nhat",
    Monday: "Thu Hai",
    Tuesday: "Thu Ba",
    Wednesday: "Thu Tu",
    Thursday: "Thu Nam",
    Friday: "Thu Sau",
    Saturday: "Thu Bay"
  };

  const day = moment.tz("Asia/Ho_Chi_Minh").format("dddd");
  return days[day] || day;
}

function getPermissionText(permission) {
  const level = Number(permission) || 0;
  if (level === 1) return "Support Bot";
  if (level >= 2) return "Admin Bot";
  return "Thanh Vien";
}

function sortByLengthDesc(arr, key) {
  return arr.sort((a, b) => b[key].length - a[key].length);
}

function findCommandByNameOrAlias(commands, keyword) {
  const loweredKeyword = keyword.toLowerCase();

  for (const command of commands.values()) {
    if (command.config.name.toLowerCase() === loweredKeyword) {
      return command;
    }

    if (
      Array.isArray(command.config.aliases) &&
      command.config.aliases.some(alias => String(alias).toLowerCase() === loweredKeyword)
    ) {
      return command;
    }
  }

  return null;
}

module.exports.run = async function ({ api, event, args, Threads }) {
  const { threadId, type, data } = event;
  const senderId = String(data?.uidFrom || "");
  const commands = global.client.commands;
  const config = global.config || {};
  const admin = Array.isArray(config.admin_bot) ? config.admin_bot.map(String) : [];
  const botName = config.name_bot || "Zeid Bot";
  const argType = args[0] ? args[0].toLowerCase() : "";
  const threadData = await Threads.getData(threadId);
  const threadInfo = threadData?.data || {};
  const currentPrefix = threadInfo.prefix || config.prefix || "/";
  let msg = "";

  if (argType === "all") {
    const commandsList = Array.from(commands.values())
      .map((command, index) =>
        `${index + 1}. ${command.config.name}\n📝 Mo ta: ${command.config.description}\n`
      )
      .join("\n");

    return api.sendMessage(commandsList, threadId, type);
  }

  if (argType) {
    let command = findCommandByNameOrAlias(commands, argType);

    if (!command) {
      const commandNames = Array.from(commands.keys());
      const checker = stringSimilarity.findBestMatch(argType, commandNames);

      if (checker.bestMatch.rating >= 0.5) {
        command = commands.get(checker.bestMatch.target);
        msg = `⚠️ Khong tim thay lenh '${argType}'.\n📌 Goi y gan nhat: '${checker.bestMatch.target}'\n`;
      } else {
        return api.sendMessage(`⚠️ Khong tim thay lenh '${argType}'.`, threadId, type);
      }
    }

    const commandConfig = command.config;
    msg += `[ HUONG DAN SU DUNG ]\n\n`;
    msg += `📜 Ten lenh: ${commandConfig.name}\n`;
    msg += `🗂️ Phien ban: ${commandConfig.version}\n`;
    msg += `🔐 Quyen han: ${getPermissionText(commandConfig.role)}\n`;
    msg += `👥 Tac gia: ${commandConfig.author}\n`;
    msg += `📝 Mo ta: ${commandConfig.description}\n`;
    msg += `🏷️ Nhom: ${commandConfig.category}\n`;
    msg += `📌 Cach dung: ${commandConfig.usage}\n`;
    msg += `⏳ Cooldowns: ${commandConfig.cooldowns}s`;

    return api.sendMessage(msg, threadId, type);
  }

  const commandsArray = Array.from(commands.values()).map(command => command.config);
  const grouped = [];

  commandsArray.forEach(command => {
    const category = command.category || "Khac";
    const name = command.name;
    let group = grouped.find(item => item.cmdCategory === category);

    if (!group) {
      group = { cmdCategory: category, nameModule: [] };
      grouped.push(group);
    }

    group.nameModule.push(name);
  });

  sortByLengthDesc(grouped, "nameModule");

  grouped.forEach(group => {
    if (group.cmdCategory.toUpperCase() === "NO PREFIX" && !admin.includes(senderId)) {
      return;
    }

    msg += `[ ${group.cmdCategory.toUpperCase()} ]\n`;
    msg += `📝 Tong lenh: ${group.nameModule.length} lenh\n`;
    msg += `${group.nameModule.join(", ")}\n\n`;
  });

  msg += `📝 Tong so lenh: ${commands.size} lenh\n`;
  msg += `👤 Tong admin bot: ${admin.length}\n`;
  msg += `👾 Ten bot: ${botName}\n`;
  msg += `⏰ Hom nay la: ${getDayVN()}\n`;
  msg += `⏱️ Thoi gian: ${moment.tz("Asia/Ho_Chi_Minh").format("HH:mm:ss | DD/MM/YYYY")}\n`;
  msg += `${currentPrefix}help + ten lenh de xem chi tiet\n`;
  msg += `${currentPrefix}help + all de xem tat ca lenh`;

  return api.sendMessage({ msg, ttl: 15000 }, threadId, type);
};
