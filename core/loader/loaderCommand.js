const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");
const logger = require("../../utils/logger");
const Users = require("../controller/controllerUsers");
const Threads = require("../controller/controllerThreads");

const ONLOAD_CONCURRENCY = 100;

function extractDependencies(filePath) {
  try {
    const content = fs.readFileSync(filePath, "utf8");
    const match = content.match(/dependencies\s*:\s*{([\s\S]*?)}/);
    if (!match) return {};

    const dependencies = {};
    const entryRegex = /(?:["']([^"']+)["']|([@\w./-]+))\s*:\s*(?:["']([^"']*)["']|([@\w./-]+))?/g;
    let entryMatch;

    while ((entryMatch = entryRegex.exec(match[1])) !== null) {
      const pkgName = entryMatch[1] || entryMatch[2];
      const version = entryMatch[3] ?? entryMatch[4] ?? "";
      if (pkgName) {
        dependencies[pkgName] = version;
      }
    }

    return dependencies;
  } catch (error) {
    logger.log(`Loi khi doc dependencies tu ${filePath}: ${error.message}`, "error");
    return {};
  }
}

async function loadCommands(commandName = null) {
  const dir = path.join(__dirname, "../..", "plugins", "commands");
  const files = commandName
    ? [`${commandName.replace(/\.js$/, "")}.js`]
    : fs.readdirSync(dir).filter(file => file.endsWith(".js"));

  let shouldRestart = false;
  const onLoadTasks = [];
  const loadErrors = [];

  for (const file of files) {
    const filePath = path.join(dir, file);

    if (!fs.existsSync(filePath)) {
      const errorMessage = `Khong tim thay file: ${file}`;
      logger.log(errorMessage, "error");
      loadErrors.push(errorMessage);
      continue;
    }

    const dependencies = extractDependencies(filePath);

    for (const [pkgName, version] of Object.entries(dependencies)) {
      try {
        require.resolve(pkgName);
      } catch {
        logger.log(`Dang cai package cho ${file}: ${pkgName}@${version || "latest"}`, "info");
        try {
          execSync(`npm install ${pkgName}@${version || "latest"}`, {
            stdio: "inherit",
            cwd: path.join(__dirname, "../../")
          });
          logger.log(`Da cai xong ${pkgName}`, "info");
          shouldRestart = true;
        } catch (error) {
          const errorMessage = `Loi khi cai ${pkgName} cho ${file}: ${error.message}`;
          logger.log(errorMessage, "error");
          loadErrors.push(errorMessage);
        }
      }
    }

    if (shouldRestart) {
      continue;
    }

    try {
      delete require.cache[require.resolve(filePath)];
    } catch {
      // Ignore cache miss
    }

    let command;
    try {
      command = require(filePath);
    } catch (error) {
      const errorMessage = `Khong the require file ${file}: ${error.message}`;
      logger.log(errorMessage, "error");
      loadErrors.push(errorMessage);
      continue;
    }

    if (
      !command.config ||
      typeof command.config.name !== "string" ||
      command.config.name.trim().length === 0 ||
      !Number.isFinite(Number(command.config.cooldowns)) ||
      typeof command.run !== "function"
    ) {
      const errorMessage = `Command ${file} khong hop le`;
      logger.log(errorMessage, "warn");
      loadErrors.push(errorMessage);
      continue;
    }

    const name = command.config.name.toLowerCase();
    if (global.client.commands.has(name)) {
      logger.log(`Command name bi trung va se bi ghi de: ${name} (${file})`, "warn");
    }
    global.client.commands.set(name, command);

    if (typeof command.onLoad === "function") {
      onLoadTasks.push(async () => {
        logger.log(`Dang chay onLoad cho command ${name}`, "info");
        try {
          await command.onLoad({ api: global.api, Users, Threads });
        } catch (error) {
          const errorMessage = `Loi trong onLoad cua command ${name}: ${error.message}`;
          logger.log(errorMessage, "error");
          loadErrors.push(errorMessage);
        }
      });
    }
  }

  if (!shouldRestart && onLoadTasks.length > 0) {
    let idx = 0;
    const workers = Array.from(
      { length: Math.min(ONLOAD_CONCURRENCY, onLoadTasks.length) },
      async () => {
        while (idx < onLoadTasks.length) {
          const current = onLoadTasks[idx++];
          await current();
        }
      }
    );
    await Promise.all(workers);
  }

  logger.log(
    commandName
      ? `Da tai lai command "${commandName}"`
      : `Da tai thanh cong ${global.client.commands.size} lenh`,
    "info"
  );

  if (loadErrors.length > 0) {
    logger.log(`Co ${loadErrors.length} loi khi load command`, "warn");
  }

  if (shouldRestart && commandName == null) {
    logger.log("Da cai them package. Dang khoi dong lai bot...", "warn");
    process.exit(2);
  }

  return {
    status: loadErrors.length === 0,
    restart: shouldRestart,
    error: loadErrors.join(" | ") || null
  };
}

module.exports = loadCommands;
