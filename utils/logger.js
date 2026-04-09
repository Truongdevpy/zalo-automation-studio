const chalk = require("chalk");
const { DateTime } = require("luxon");
const axios = require("axios");

const VERSION_URL = "https://raw.githubusercontent.com/Shinchan0911/Zeid_Bot/refs/heads/main/package.json";
const VERSION_CHECK_TIMEOUT_MS = 5000;

function normalizeLogMessage(data) {
  if (data instanceof Error) {
    return data.stack || data.message;
  }

  if (typeof data === "string") {
    return data;
  }

  try {
    return JSON.stringify(data);
  } catch {
    return String(data);
  }
}

function getTimestamp() {
  const now = DateTime.now().setZone("Asia/Ho_Chi_Minh");
  return `[${now.toFormat("HH:mm:ss")}]`;
}

function log(data, option) {
  const time = getTimestamp();
  const message = normalizeLogMessage(data);

  switch (option) {
    case "warn":
      console.log(chalk.bold.hex("#FFD700")(time + " » ") + message);
      break;
    case "error":
      console.log(chalk.bold.hex("#FF0000")(time + " » ") + message);
      break;
    case "info":
      console.log(chalk.bold.hex("#00BFFF")(time + " » ") + message);
      break;
    default:
      console.log(chalk.bold.hex("#00BFFF")(time + " » ") + message);
  }
}

async function fetchLatestVersion() {
  try {
    const response = await axios.get(VERSION_URL, {
      timeout: VERSION_CHECK_TIMEOUT_MS
    });
    return response?.data?.version || null;
  } catch (error) {
    log(`Khong the kiem tra phien ban moi: ${error.message || error}`, "warn");
    return null;
  }
}

async function printBanner() {
  const projectVersion = require("../package.json").version;
  const newVersion = await fetchLatestVersion();

  console.clear();
  console.log(
    chalk.cyanBright(`
███████╗███████╗██╗██████╗     ██████╗  ██████╗ ████████╗
╚══███╔╝██╔════╝██║██╔══██╗    ██╔══██╗██╔═══██╗╚══██╔══╝
  ███╔╝ █████╗  ██║██║  ██║    ██████╔╝██║   ██║   ██║
 ███╔╝  ██╔══╝  ██║██║  ██║    ██╔══██╗██║   ██║   ██║
███████╗███████╗██║██████╔╝    ██████╔╝╚██████╔╝   ██║
╚══════╝╚══════╝╚═╝╚═════╝     ╚═════╝  ╚═════╝    ╚═╝
`)
  );

  console.log(chalk.gray("==================================================================="));
  console.log("» " + chalk.green("Version: ") + chalk.white(projectVersion));
  console.log("» " + chalk.green("Author : ") + chalk.white("ShinTHL09, NLam182"));
  console.log("» " + chalk.green("Github : ") + chalk.underline("https://github.com/Shinchan0911/Zeid_Bot"));
  console.log(chalk.gray("===================================================================\n"));

  if (newVersion && projectVersion !== newVersion) {
    log("New version: " + newVersion + "\n", "warn");
  }
}

module.exports = {
  log,
  printBanner
};
