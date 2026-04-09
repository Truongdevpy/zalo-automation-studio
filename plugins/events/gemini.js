const axios = require("axios");
const fs = require("fs").promises;
const path = require("path");
const logger = require("../../utils/logger");

module.exports.config = {
  event_type: ["message"],
  name: "gemini",
  version: "1.1.0",
  author: "tuan",
  description: "Tro chuyen voi AI",
  dependencies: {}
};

const STATIC_API_KEYS = [""];
const GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={}";
const COMMAND_NAME = "gemini";
const REQUEST_TIMEOUT_MS = 15000;
const MAX_PROMPT_LENGTH = 340;

function getGeminiApiKeys() {
  const configKeys = Array.isArray(global.config?.gemini_api_keys)
    ? global.config.gemini_api_keys
    : [];
  const envKeys = String(process.env.GEMINI_API_KEYS || "").split(",");

  return [...new Set(
    [...STATIC_API_KEYS, ...configKeys, ...envKeys]
      .map(key => String(key || "").trim())
      .filter(Boolean)
  )];
}

function buildPrompt(prompt) {
  const normalizedPrompt = String(prompt || "").trim();
  const suffix = "Tra loi ngan gon, ro rang va khong vuot qua 340 chu.";
  return `${normalizedPrompt} ${suffix}`.trim().slice(0, MAX_PROMPT_LENGTH);
}

function extractResponseText(result) {
  const parts = result?.candidates?.[0]?.content?.parts;
  if (!Array.isArray(parts)) {
    return "";
  }

  return parts
    .map(part => part?.text || "")
    .filter(Boolean)
    .join("\n")
    .trim();
}

async function callGemini(parts) {
  const apiKeys = getGeminiApiKeys();
  if (apiKeys.length === 0) {
    return { error: "Chua cau hinh Gemini API key." };
  }

  let lastError = "Khong the ket noi Gemini API.";

  for (const key of apiKeys) {
    const url = GEMINI_API_URL.replace("{}", key);

    try {
      const response = await axios.post(
        url,
        { contents: [{ parts }] },
        {
          headers: { "Content-Type": "application/json" },
          timeout: REQUEST_TIMEOUT_MS
        }
      );

      if (response.status === 200 && !response.data?.error) {
        const text = extractResponseText(response.data);
        return { text };
      }

      const errorCode = response.data?.error?.code;
      lastError = response.data?.error?.message || lastError;
      if (![429, 503].includes(errorCode)) {
        break;
      }
    } catch (error) {
      const errorCode = error?.response?.data?.error?.code;
      lastError = error?.response?.data?.error?.message || error.message || String(error);
      if (![429, 503].includes(errorCode)) {
        break;
      }
    }
  }

  return { error: lastError };
}

async function sendGeminiText(api, threadId, type, prompt) {
  const result = await callGemini([{ text: prompt }]);
  if (result.error) {
    return api.sendMessage(`❌ ${result.error}`, threadId, type);
  }

  const text = result.text || "⚠️ Gemini khong tra ve noi dung.";
  return api.sendMessage(text, threadId, type);
}

async function sendGeminiImage(api, threadId, type, imageUrl, prompt) {
  if (!imageUrl) {
    return api.sendMessage("❌ Khong tim thay anh de gui sang Gemini.", threadId, type);
  }

  const tempDir = path.join(__dirname, "temp");
  const imagePath = path.join(tempDir, `image_${threadId}.jpg`);

  try {
    await fs.mkdir(tempDir, { recursive: true });
    const response = await axios.get(imageUrl, {
      responseType: "arraybuffer",
      timeout: REQUEST_TIMEOUT_MS
    });
    await fs.writeFile(imagePath, response.data);

    const imageBuffer = await fs.readFile(imagePath);
    const result = await callGemini([
      { text: prompt },
      {
        inline_data: {
          mime_type: "image/jpeg",
          data: imageBuffer.toString("base64")
        }
      }
    ]);

    if (result.error) {
      return api.sendMessage(`❌ ${result.error}`, threadId, type);
    }

    const text = result.text || "⚠️ Gemini khong tra ve mo ta cho anh nay.";
    return api.sendMessage(text, threadId, type);
  } finally {
    await fs.unlink(imagePath).catch(() => {});
  }
}

module.exports.run = async function ({ api, event }) {
  if (event._isSpam) {
    return;
  }

  const threadId = event?.threadId;
  const type = event?.type;
  const data = event?.data || {};
  const textContent = typeof data.content === "string"
    ? data.content
    : data.content?.title;

  if (typeof textContent !== "string") {
    return;
  }

  const normalizedText = textContent.trim();
  if (!normalizedText.toLowerCase().startsWith(COMMAND_NAME)) {
    return;
  }

  const prompt = buildPrompt(normalizedText.slice(COMMAND_NAME.length));

  try {
    if (typeof data.content === "string") {
      await sendGeminiText(api, threadId, type, prompt);
      return;
    }

    const imageUrl = data.content?.href || data.content?.thumb;
    await sendGeminiImage(api, threadId, type, imageUrl, prompt);
  } catch (error) {
    logger.log(`[GEMINI] thread=${threadId || "unknown"} ${error?.stack || error?.message || error}`, "error");
    await api.sendMessage("❌ Khong the xu ly yeu cau Gemini.", threadId, type).catch(() => {});
  }
};
