const {
  bootstrap,
  overrideConsoleToStderr,
} = require("./_zca_common");

overrideConsoleToStderr();

function safeWrite(payload) {
  process.stdout.write(JSON.stringify(payload) + "\n");
}

async function main() {
  const listeners = String(process.argv[2] || "message")
    .split(",")
    .map(item => item.trim())
    .filter(Boolean);
  let profile = {};
  try {
    profile = process.argv[3] ? JSON.parse(process.argv[3]) : {};
  } catch (error) {
    throw new Error(`Khong parse duoc profile listener: ${error.message}`);
  }
  const projectDir = process.cwd();
  const api = await bootstrap(projectDir, profile);

  if (!api.listener || typeof api.listener.on !== "function" || typeof api.listener.start !== "function") {
    throw new Error("zca-js listener khong san sang.");
  }

  for (const listenerName of listeners) {
    api.listener.on(listenerName, data => {
      safeWrite({
        type: "event",
        listener: listenerName,
        timestamp: new Date().toISOString(),
        data,
      });
    });
  }

  safeWrite({
    type: "ready",
    listeners,
    timestamp: new Date().toISOString(),
  });

  api.listener.start();

  const shutdown = () => {
    try {
      if (api.listener && typeof api.listener.stop === "function") {
        api.listener.stop();
      }
    } finally {
      process.exit(0);
    }
  };

  process.on("SIGTERM", shutdown);
  process.on("SIGINT", shutdown);
}

main().catch(error => {
  process.stderr.write((error?.stack || error?.message || String(error)) + "\n");
  process.exit(1);
});
