const fs = require("fs");
const path = require("path");

const { ensureRuntimePolyfills, loadConfig, overrideConsoleToStderr } = require("./_zca_common");

ensureRuntimePolyfills();

const { LoginQRCallbackEventType, Zalo } = require("zca-js");

overrideConsoleToStderr();

function writeEvent(payload) {
  process.stdout.write(JSON.stringify(payload) + "\n");
}

function saveBase64Image(base64String, outputPath) {
  const matches = String(base64String || "").match(/^data:(image\/\w+);base64,(.+)$/);
  const base64Data = matches ? matches[2] : String(base64String || "");
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  fs.writeFileSync(outputPath, Buffer.from(base64Data, "base64"));
}

function normalizeRelativePath(filePath) {
  return String(filePath || "").replace(/\\/g, "/");
}

function siblingRelative(baseFile, siblingName) {
  const normalized = normalizeRelativePath(baseFile);
  const dirName = path.posix.dirname(normalized);
  return dirName === "." ? siblingName : path.posix.join(dirName, siblingName);
}

function persistSession(accountPath, cookiePath, cookieRelative, payload) {
  const cookie = payload.cookie;
  const imei = payload.imei;
  const userAgent = payload.userAgent;
  if (!cookie || !imei || !userAgent) {
    return false;
  }

  fs.mkdirSync(path.dirname(cookiePath), { recursive: true });
  fs.writeFileSync(cookiePath, JSON.stringify(cookie, null, 2), "utf8");
  fs.writeFileSync(
    accountPath,
    JSON.stringify(
      {
        imei,
        userAgent,
        cookie: cookieRelative,
      },
      null,
      2
    ),
    "utf8"
  );
  return true;
}

async function main() {
  let profile = {};
  try {
    profile = process.argv[2] ? JSON.parse(process.argv[2]) : {};
  } catch (error) {
    throw new Error(`Khong parse duoc profile QR login: ${error.message}`);
  }

  const projectDir = process.cwd();
  const config = loadConfig(projectDir, { ...profile, login_qrcode: true });
  const zalo = new Zalo(config.zca_js_config || {});

  const accountRelative = normalizeRelativePath(config.account_file || profile.account_file || "account.json");
  const accountPath = path.join(projectDir, accountRelative);
  fs.mkdirSync(path.dirname(accountPath), { recursive: true });

  let accountData = {};
  if (fs.existsSync(accountPath)) {
    try {
      accountData = JSON.parse(fs.readFileSync(accountPath, "utf8"));
    } catch (_error) {
      accountData = {};
    }
  }

  const cookieRelative = normalizeRelativePath(accountData.cookie || siblingRelative(accountRelative, "cookie.json"));
  const cookiePath = path.join(projectDir, cookieRelative);
  const qrRelative = normalizeRelativePath(config.qrcode_path || siblingRelative(accountRelative, "qr.png"));
  const qrPath = path.isAbsolute(qrRelative) ? qrRelative : path.join(projectDir, qrRelative);

  writeEvent({
    type: "status",
    message: `Dang khoi tao QR login cho ${profile.name || accountRelative}`,
    profile: profile.name || "Default",
    account_file: accountRelative,
    qr_path: qrPath,
  });

  const api = await zalo.loginQR(
    {
      qrPath,
      userAgent: accountData.userAgent || "",
    },
    async qrEvent => {
      const callbackType = qrEvent && typeof qrEvent === "object" ? qrEvent.type : undefined;
      const actions = qrEvent && typeof qrEvent === "object" ? qrEvent.actions || {} : {};
      const data = qrEvent && typeof qrEvent === "object" ? qrEvent.data || {} : {};
      const image = data.image;
      const code = data.code;

      if (callbackType === LoginQRCallbackEventType.QRCodeGenerated || (image && !data.cookie)) {
        try {
          saveBase64Image(image, qrPath);
        } catch (_error) {
          // ignore save errors here and still emit qr event
        }
        writeEvent({
          type: "qr",
          profile: profile.name || "Default",
          qr_path: qrPath,
          image,
          code: code || "",
          message: "Vui long mo app Zalo va quet QR code.",
        });
        return;
      }

      if (callbackType === LoginQRCallbackEventType.QRCodeScanned) {
        writeEvent({
          type: "status",
          profile: profile.name || "Default",
          message: "Da quet QR. Hay xac nhan dang nhap tren dien thoai.",
          display_name: data.display_name || "",
        });
        return;
      }

      if (callbackType === LoginQRCallbackEventType.QRCodeExpired) {
        writeEvent({
          type: "status",
          profile: profile.name || "Default",
          message: "QR da het han. Dang tao ma moi...",
        });
        if (actions && typeof actions.retry === "function") {
          await actions.retry();
        }
        return;
      }

      if (callbackType === LoginQRCallbackEventType.QRCodeDeclined) {
        writeEvent({
          type: "declined",
          profile: profile.name || "Default",
          qr_path: qrPath,
          code: code || "",
          message: "Ban da tu choi dang nhap tren dien thoai.",
        });
        return;
      }

      if (callbackType === LoginQRCallbackEventType.GotLoginInfo || (data.userAgent && data.cookie && data.imei)) {
        const saved = persistSession(accountPath, cookiePath, cookieRelative, data);
        if (saved) {
          writeEvent({
            type: "authenticated",
            profile: profile.name || "Default",
            account_file: accountRelative,
            cookie_file: cookieRelative,
            qr_path: qrPath,
            message: "Da nhan du lieu session, dang hoan tat dang nhap.",
          });
        }
      }
    }
  );

  let ownId = "";
  try {
    if (api && typeof api.getOwnId === "function") {
      ownId = await api.getOwnId();
    }
  } catch (_error) {
    ownId = "";
  }

  writeEvent({
    type: "success",
    profile: profile.name || "Default",
    account_file: accountRelative,
    cookie_file: cookieRelative,
    qr_path: qrPath,
    own_id: ownId,
    message: "Dang nhap QR thanh cong va da luu session.",
  });
}

main().catch(error => {
  process.stderr.write((error?.stack || error?.message || String(error)) + "\n");
  process.exit(1);
});
