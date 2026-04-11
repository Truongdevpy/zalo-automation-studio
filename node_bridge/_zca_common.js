const fs = require("fs");
const http = require("http");
const https = require("https");
const path = require("path");
const zlib = require("zlib");
const YAML = require("yaml");

class SimpleHeaders {
  constructor(init = undefined) {
    this.map = new Map();
    if (init instanceof SimpleHeaders) {
      for (const [key, value] of init.entries()) {
        this.set(key, value);
      }
      return;
    }
    if (Array.isArray(init)) {
      for (const [key, value] of init) {
        this.append(key, value);
      }
      return;
    }
    if (init && typeof init === "object") {
      for (const [key, value] of Object.entries(init)) {
        if (Array.isArray(value)) {
          for (const item of value) {
            this.append(key, item);
          }
        } else if (value !== undefined) {
          this.set(key, value);
        }
      }
    }
  }

  _normalizeKey(key) {
    return String(key || "").toLowerCase();
  }

  append(key, value) {
    const normalized = this._normalizeKey(key);
    const existing = this.map.get(normalized);
    const text = String(value);
    this.map.set(normalized, existing ? `${existing}, ${text}` : text);
  }

  set(key, value) {
    this.map.set(this._normalizeKey(key), String(value));
  }

  get(key) {
    return this.map.get(this._normalizeKey(key)) ?? null;
  }

  has(key) {
    return this.map.has(this._normalizeKey(key));
  }

  delete(key) {
    this.map.delete(this._normalizeKey(key));
  }

  entries() {
    return this.map.entries();
  }

  [Symbol.iterator]() {
    return this.entries();
  }

  toObject() {
    return Object.fromEntries(this.map.entries());
  }
}

class SimpleResponse {
  constructor(buffer, options = {}) {
    this.buffer = Buffer.isBuffer(buffer) ? buffer : Buffer.from(buffer || "");
    this.status = Number(options.status || 200);
    this.statusText = String(options.statusText || "");
    this.ok = this.status >= 200 && this.status < 300;
    this.url = String(options.url || "");
    this.headers = options.headers instanceof SimpleHeaders ? options.headers : new SimpleHeaders(options.headers);
  }

  async text() {
    return this.buffer.toString("utf8");
  }

  async json() {
    return JSON.parse(await this.text());
  }

  async arrayBuffer() {
    const view = this.buffer.buffer.slice(this.buffer.byteOffset, this.buffer.byteOffset + this.buffer.byteLength);
    return view;
  }
}

function mergeHeaders(inputHeaders, extraHeaders) {
  const headers = new SimpleHeaders(inputHeaders);
  if (extraHeaders && typeof extraHeaders === "object") {
    for (const [key, value] of Object.entries(extraHeaders)) {
      if (!headers.has(key)) {
        headers.set(key, value);
      }
    }
  }
  return headers;
}

function decodeBodyBuffer(buffer, encoding) {
  const normalized = String(encoding || "").toLowerCase();
  if (!normalized || normalized === "identity") {
    return buffer;
  }
  if (normalized.includes("gzip")) {
    return zlib.gunzipSync(buffer);
  }
  if (normalized.includes("deflate")) {
    return zlib.inflateSync(buffer);
  }
  if (normalized.includes("br") && typeof zlib.brotliDecompressSync === "function") {
    return zlib.brotliDecompressSync(buffer);
  }
  return buffer;
}

function normalizeSetCookieHeader(cookieHeader) {
  return String(cookieHeader || "").replace(/Expires=([A-Za-z]{3}),\s/gi, "Expires=$1 ");
}

function isStreamLike(value) {
  return !!value && typeof value.pipe === "function";
}

function toRequestBody(body) {
  if (body == null) {
    return null;
  }
  if (Buffer.isBuffer(body)) {
    return body;
  }
  if (typeof body === "string") {
    return Buffer.from(body);
  }
  if (body instanceof URLSearchParams) {
    return Buffer.from(body.toString());
  }
  if (body instanceof ArrayBuffer) {
    return Buffer.from(body);
  }
  if (ArrayBuffer.isView(body)) {
    return Buffer.from(body.buffer, body.byteOffset, body.byteLength);
  }
  return null;
}

function createFetchPolyfill() {
  return async function fetchPolyfill(url, options = {}) {
    return new Promise((resolve, reject) => {
      const parsedUrl = new URL(String(url));
      const transport = parsedUrl.protocol === "https:" ? https : http;
      const headers = options.headers instanceof SimpleHeaders ? options.headers : new SimpleHeaders(options.headers);
      const body = options.body;
      const requestBody = toRequestBody(body);
      const isFormData = body && typeof body.getHeaders === "function";
      const finalHeaders = isFormData ? mergeHeaders(headers, body.getHeaders()) : headers;
      if (requestBody && !finalHeaders.has("content-length")) {
        finalHeaders.set("content-length", String(requestBody.length));
      }

      const requestOptions = {
        protocol: parsedUrl.protocol,
        hostname: parsedUrl.hostname,
        port: parsedUrl.port || undefined,
        path: `${parsedUrl.pathname}${parsedUrl.search}`,
        method: String(options.method || "GET").toUpperCase(),
        headers: finalHeaders.toObject(),
        agent: options.agent,
      };

      const request = transport.request(requestOptions, response => {
        const chunks = [];
        response.on("data", chunk => chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk)));
        response.on("end", () => {
          const rawBuffer = Buffer.concat(chunks);
          let decodedBuffer = rawBuffer;
          try {
            decodedBuffer = decodeBodyBuffer(rawBuffer, response.headers["content-encoding"]);
          } catch (_error) {
            decodedBuffer = rawBuffer;
          }

          const responseHeaders = new SimpleHeaders(response.headers);
          if (Array.isArray(response.headers["set-cookie"]) && response.headers["set-cookie"].length > 0) {
            responseHeaders.set(
              "set-cookie",
              response.headers["set-cookie"].map(item => normalizeSetCookieHeader(item)).join(", ")
            );
          } else if (typeof response.headers["set-cookie"] === "string" && response.headers["set-cookie"]) {
            responseHeaders.set("set-cookie", normalizeSetCookieHeader(response.headers["set-cookie"]));
          }

          resolve(
            new SimpleResponse(decodedBuffer, {
              status: response.statusCode || 0,
              statusText: response.statusMessage || "",
              headers: responseHeaders,
              url: parsedUrl.toString(),
            })
          );
        });
      });

      request.on("error", reject);

      if (options.signal) {
        const abortSignal = options.signal;
        if (abortSignal.aborted) {
          request.destroy(new Error("The operation was aborted."));
          return reject(new Error("The operation was aborted."));
        }
        abortSignal.addEventListener(
          "abort",
          () => {
            request.destroy(new Error("The operation was aborted."));
            reject(new Error("The operation was aborted."));
          },
          { once: true }
        );
      }

      if (isFormData && isStreamLike(body)) {
        body.pipe(request);
        return;
      }

      if (requestBody) {
        request.write(requestBody);
      }
      request.end();
    });
  };
}

function ensureRuntimePolyfills() {
  if (typeof global.Headers !== "function") {
    global.Headers = SimpleHeaders;
  }
  if (typeof global.fetch !== "function") {
    global.fetch = createFetchPolyfill();
  }
}

ensureRuntimePolyfills();

const zca = require("zca-js");

function overrideConsoleToStderr() {
  const write = (...args) => process.stderr.write(args.join(" ") + "\n");
  console.log = write;
  console.info = write;
  console.warn = write;
  console.error = write;
}

function readJsonStdin() {
  return new Promise((resolve, reject) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", chunk => {
      data += chunk;
    });
    process.stdin.on("end", () => {
      try {
        resolve(data.trim() ? JSON.parse(data) : {});
      } catch (error) {
        reject(error);
      }
    });
    process.stdin.on("error", reject);
  });
}

function loadConfig(projectDir, profile = {}) {
  const configPath = path.join(projectDir, "config.yml");
  const raw = fs.readFileSync(configPath, "utf8");
  const config = YAML.parse(raw) || {};
  config.login_qrcode = Boolean(profile.login_qrcode);

  if (profile.account_file) {
    config.account_file = String(profile.account_file);
  }

  if (!config.zca_js_config || typeof config.zca_js_config !== "object") {
    config.zca_js_config = {};
  }
  if (typeof config.zca_js_config.polyfill !== "function") {
    config.zca_js_config.polyfill = global.fetch;
  }

  if (profile.proxy) {
    config.zca_js_config.proxy = profile.proxy;
  }

  return config;
}

async function bootstrap(projectDir, profile = {}) {
  const config = loadConfig(projectDir, profile);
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

function resolveEnumPath(pathText) {
  const parts = String(pathText).split(".");
  let current = zca;
  for (const part of parts) {
    if (!current || typeof current !== "object" || !(part in current)) {
      return undefined;
    }
    current = current[part];
  }
  return current;
}

function resolveValue(value, projectDir) {
  if (Array.isArray(value)) {
    return value.map(item => resolveValue(item, projectDir));
  }

  if (typeof value === "string") {
    if (value.startsWith("$")) {
      const enumValue = resolveEnumPath(value.slice(1));
      if (enumValue !== undefined) {
        return enumValue;
      }
    }
    return value;
  }

  if (value && typeof value === "object") {
    if ("$path" in value) {
      const filePath = String(value.$path || "");
      return path.isAbsolute(filePath) ? filePath : path.join(projectDir, filePath);
    }

    const resolved = {};
    for (const [key, item] of Object.entries(value)) {
      resolved[key] = resolveValue(item, projectDir);
    }
    return resolved;
  }

  return value;
}

function safeSerialize(value) {
  const seen = new WeakSet();
  return JSON.stringify(
    value,
    (_key, currentValue) => {
      if (typeof currentValue === "bigint") {
        return currentValue.toString();
      }
      if (Buffer.isBuffer(currentValue)) {
        return {
          type: "Buffer",
          length: currentValue.length,
        };
      }
      if (currentValue && typeof currentValue === "object") {
        if (seen.has(currentValue)) {
          return "[Circular]";
        }
        seen.add(currentValue);
      }
      return currentValue;
    },
    2
  );
}

module.exports = {
  bootstrap,
  ensureRuntimePolyfills,
  loadConfig,
  overrideConsoleToStderr,
  readJsonStdin,
  resolveValue,
  safeSerialize,
};
