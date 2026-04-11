const path = require("path");

const {
  bootstrap,
  overrideConsoleToStderr,
  readJsonStdin,
  resolveValue,
  safeSerialize,
} = require("./_zca_common");

overrideConsoleToStderr();

async function main() {
  const payload = await readJsonStdin();
  const action = String(payload.action || "execute");
  const projectDir = process.cwd();
  const profile = payload.profile && typeof payload.profile === "object" ? payload.profile : {};

  if (action !== "execute") {
    throw new Error(`Action khong duoc ho tro: ${action}`);
  }

  const method = String(payload.method || "").trim();
  if (!method) {
    throw new Error("Thieu method can goi.");
  }

  const args = Array.isArray(payload.args) ? payload.args.map(item => resolveValue(item, projectDir)) : [];
  const api = await bootstrap(projectDir, profile);
  const target = api[method];
  if (typeof target !== "function") {
    throw new Error(`zca-js API khong ho tro method: ${method}`);
  }

  const result = await target.apply(api, args);
  process.stdout.write(
    safeSerialize({
      ok: true,
      method,
      args,
      result,
    })
  );
}

main().catch(error => {
  process.stderr.write((error?.stack || error?.message || String(error)) + "\n");
  process.exit(1);
});
