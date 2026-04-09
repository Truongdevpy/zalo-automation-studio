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

async function loadEvents(dir = path.join(__dirname, "../..", "plugins", "events")) {
  const files = fs.readdirSync(dir).filter(file => file.endsWith(".js"));
  let shouldRestart = false;
  const onLoadTasks = [];
  const loadErrors = [];

  for (const file of files) {
    const filePath = path.join(dir, file);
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

    let event;
    try {
      event = require(filePath);
    } catch (error) {
      const errorMessage = `Khong the require file ${file}: ${error.message}`;
      logger.log(errorMessage, "error");
      loadErrors.push(errorMessage);
      continue;
    }

    if (
      !event.config ||
      !Array.isArray(event.config.event_type) ||
      typeof event.run !== "function"
    ) {
      const errorMessage = `Event ${file} khong hop le`;
      logger.log(errorMessage, "warn");
      loadErrors.push(errorMessage);
      continue;
    }

    const eventName = event.config.name?.toLowerCase() || file.replace(/\.js$/, "");
    if (global.client.events.has(eventName)) {
      logger.log(`Event name bi trung va se bi ghi de: ${eventName} (${file})`, "warn");
    }
    global.client.events.set(eventName, event);

    if (typeof event.onLoad === "function") {
      onLoadTasks.push(async () => {
        try {
          await event.onLoad({ api: global.api, Users, Threads });
        } catch (error) {
          const errorMessage = `Loi trong onLoad cua event ${eventName}: ${error.message}`;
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

  logger.log(`Da tai ${global.client.events.size} event module`, "info");

  if (loadErrors.length > 0) {
    logger.log(`Co ${loadErrors.length} loi khi load event`, "warn");
  }

  if (shouldRestart) {
    logger.log("Da cai them package moi, dang khoi dong lai bot...", "warn");
    process.exit(2);
  }

  return {
    status: loadErrors.length === 0,
    restart: shouldRestart,
    error: loadErrors.join(" | ") || null
  };
}

module.exports = loadEvents;
