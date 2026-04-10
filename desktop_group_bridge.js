const fs = require("fs");
const path = require("path");
const YAML = require("yaml");
const { ThreadType } = require("zca-js");

console.log = (...args) => process.stderr.write(args.join(" ") + "\n");
console.info = (...args) => process.stderr.write(args.join(" ") + "\n");
console.warn = (...args) => process.stderr.write(args.join(" ") + "\n");
console.error = (...args) => process.stderr.write(args.join(" ") + "\n");

function readStdin() {
  return new Promise((resolve, reject) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", chunk => {
      data += chunk;
    });
    process.stdin.on("end", () => resolve(data));
    process.stdin.on("error", reject);
  });
}

function loadConfig(projectDir) {
  const configPath = path.join(projectDir, "config.yml");
  const raw = fs.readFileSync(configPath, "utf8");
  const config = YAML.parse(raw) || {};
  config.login_qrcode = false;
  return config;
}

function readLines(filePath) {
  if (!fs.existsSync(filePath)) {
    return [];
  }
  return fs.readFileSync(filePath, "utf8").split(/\r?\n/).map(line => line.trim()).filter(Boolean);
}

function appendUnique(filePath, line) {
  const lines = readLines(filePath);
  if (!lines.includes(line)) {
    fs.appendFileSync(filePath, line + "\n", "utf8");
  }
}

function isValidLink(link) {
  return /^https:\/\/zalo\.me\/g\/[a-zA-Z0-9]+$/.test(String(link || "").trim());
}

function toErrorMessage(error) {
  return error?.message || String(error);
}

async function bootstrap(projectDir) {
  const config = loadConfig(projectDir);
  global.client = {
    commands: new Map(),
    events: new Map(),
    cooldowns: new Map(),
  };
  global.users = {
    admin: Array.isArray(config.admin_bot) ? config.admin_bot.map(String) : [],
    support: Array.isArray(config.support_bot) ? config.support_bot.map(String) : [],
  };
  global.config = config;
  global.api = null;

  const login = require(path.join(projectDir, "core", "login"));
  const api = await login();
  global.api = api;
  return api;
}

async function joinLinks(api, projectDir, payload) {
  const joinedFile = path.join(projectDir, "nhomdathamgia.txt");
  const links = Array.isArray(payload.links) ? payload.links.map(item => String(item).trim()).filter(Boolean) : [];
  const results = [];
  let successCount = 0;
  let failCount = 0;
  let pendingCount = 0;

  for (const link of links) {
    if (!isValidLink(link)) {
      failCount++;
      results.push({
        link,
        ok: false,
        status: "invalid_link",
        groupId: "",
        name: "",
        error: "Link nhom khong hop le.",
      });
      continue;
    }

    let groupId = "";
    let name = "";
    if (typeof api.getGroupLinkInfo === "function") {
      try {
        const info = await api.getGroupLinkInfo({ link });
        groupId = String(info?.groupId || "");
        name = String(info?.name || "");
      } catch {
        // skip lookup errors
      }
    }

    // Try multiple join methods
    let joinFailed = false;
    let joinError = "";

    if (typeof api.joinGroupViaLink === "function") {
      try {
        await api.joinGroupViaLink(link);
        appendUnique(joinedFile, link);
        successCount++;
        results.push({
          link,
          ok: true,
          status: "joined",
          groupId,
          name,
          error: "",
        });
        continue;
      } catch (error) {
        joinError = toErrorMessage(error);
        if (error?.code === 178) {
          appendUnique(joinedFile, link);
          successCount++;
          results.push({
            link,
            ok: true,
            status: "already_member",
            groupId,
            name,
            error: "",
          });
          continue;
        }
        if (error?.code === 240) {
          pendingCount++;
          results.push({
            link,
            ok: true,
            status: "pending",
            groupId,
            name,
            error: "Yeu cau tham gia dang cho duyet",
          });
          continue;
        }
        joinFailed = true;
      }
    } else if (typeof api.joinGroupLink === "function") {
      try {
        await api.joinGroupLink(link);
        appendUnique(joinedFile, link);
        successCount++;
        results.push({
          link,
          ok: true,
          status: "joined",
          groupId,
          name,
          error: "",
        });
        continue;
      } catch (error) {
        joinError = toErrorMessage(error);
        if (error?.code === 178) {
          appendUnique(joinedFile, link);
          successCount++;
          results.push({
            link,
            ok: true,
            status: "already_member",
            groupId,
            name,
            error: "",
          });
          continue;
        }
        if (error?.code === 240) {
          pendingCount++;
          results.push({
            link,
            ok: true,
            status: "pending",
            groupId,
            name,
            error: "Yeu cau tham gia dang cho duyet",
          });
          continue;
        }
        joinFailed = true;
      }
    } else {
      failCount++;
      results.push({
        link,
        ok: false,
        status: "unsupported",
        groupId,
        name,
        error: "API khong ho tro join. Cap nhat zca-js!",
      });
      continue;
    }

    if (joinFailed) {
      failCount++;
      results.push({
        link,
        ok: false,
        status: "error",
        groupId,
        name,
        error: joinError || "Khong the tham gia nhom.",
      });
    }
  }

  return {
    ok: failCount === 0,
    action: "join_links",
    summary: `Thanh cong: ${successCount}, cho duyet: ${pendingCount}, loi: ${failCount}`,
    results,
  };
}

async function sendGroupMessage(api, payload) {
  const message = String(payload.message || "").trim();
  const groupIds = Array.isArray(payload.group_ids)
    ? [...new Set(payload.group_ids.map(item => String(item).trim()).filter(Boolean))]
    : [];

  if (!message) {
    throw new Error("Noi dung tin nhan khong duoc de trong.");
  }

  if (!groupIds || groupIds.length === 0) {
    throw new Error("Khong co group ID nao duoc chon.");
  }

  // Check if sendMessage exists and is callable
  if (typeof api.sendMessage !== "function") {
    throw new Error("API sendMessage khong khả dụng. Kiểm tra Cookie/Login!");
  }

  const results = [];
  let successCount = 0;
  let failCount = 0;

  for (const groupId of groupIds) {
    try {
      // Validate group ID
      if (!groupId || groupId.trim() === "") {
        failCount++;
        results.push({
          groupId: groupId || "unknown",
          ok: false,
          status: "invalid_id",
          error: "Group ID trống hoặc không hợp lệ.",
        });
        continue;
      }

      // Try to send message
      const sendResult = await api.sendMessage(message, groupId, ThreadType.Group);
      
      successCount++;
      results.push({
        groupId,
        ok: true,
        status: "sent",
        error: "",
        result: sendResult,
      });
    } catch (error) {
      failCount++;
      const errorMsg = toErrorMessage(error);
      
      // Check for specific error patterns
      let errorStatus = "error";
      if (errorMsg.includes("not found") || errorMsg.includes("không tồn tại")) {
        errorStatus = "group_not_found";
      } else if (errorMsg.includes("permission") || errorMsg.includes("quyền")) {
        errorStatus = "permission_denied";
      } else if (errorMsg.includes("blocked") || errorMsg.includes("chặn")) {
        errorStatus = "blocked";
      }
      
      results.push({
        groupId,
        ok: false,
        status: errorStatus,
        error: errorMsg,
      });
    }
  }

  return {
    ok: failCount === 0,
    action: "send_group_message",
    summary: `Gửi thành công: ${successCount}, lỗi: ${failCount}`,
    results,
  };
}

async function main() {
  const action = process.argv[2];
  if (!action) {
    throw new Error("Thieu action cho desktop_group_bridge.js");
  }

  const projectDir = process.cwd();
  const stdinRaw = await readStdin();
  const payload = stdinRaw.trim() ? JSON.parse(stdinRaw) : {};
  const api = await bootstrap(projectDir);

  let result;
  if (action === "join_links") {
    result = await joinLinks(api, projectDir, payload);
  } else if (action === "send_group_message") {
    result = await sendGroupMessage(api, payload);
  } else {
    throw new Error(`Action khong duoc ho tro: ${action}`);
  }

  process.stdout.write(JSON.stringify(result));
}

main().catch(error => {
  process.stderr.write((error?.stack || error?.message || String(error)) + "\n");
  process.exit(1);
});
