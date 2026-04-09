const path = require("path");
const fs = require("fs");
const Database = require("better-sqlite3");
const logger = require("./logger");

const dbPath = path.join(__dirname, "..", "data", "sqlite.db");

const createThreadsTable = `
  CREATE TABLE IF NOT EXISTS Threads (
    threadId TEXT PRIMARY KEY,
    data TEXT
  );
`;

const createUsersTable = `
  CREATE TABLE IF NOT EXISTS Users (
    userId TEXT PRIMARY KEY,
    data TEXT
  );
`;

const createCurrenciesTable = `
  CREATE TABLE IF NOT EXISTS Currencies (
    userId TEXT PRIMARY KEY,
    data TEXT
  );
`;

const dbDir = path.dirname(dbPath);
if (!fs.existsSync(dbDir)) {
  fs.mkdirSync(dbDir, { recursive: true });
}

const db = new Database(dbPath);

db.exec(createThreadsTable);
db.exec(createUsersTable);
db.exec(createCurrenciesTable);
logger.log("Da tai thanh cong database sqlite", "info");

function safeParseJson(raw, table, id) {
  if (typeof raw !== "string" || raw.trim().length === 0) {
    return {};
  }

  try {
    return JSON.parse(raw);
  } catch (error) {
    logger.log(`[DB] Loi parse JSON tai ${table}:${id} - ${error.message}`, "error");
    return {};
  }
}

function getData(table, idField, id) {
  const row = db.prepare(`SELECT * FROM ${table} WHERE ${idField} = ?`).get(id);

  if (!row) {
    return {
      [idField]: id,
      data: {}
    };
  }

  return {
    ...row,
    data: safeParseJson(row.data, table, id)
  };
}

function saveData(table, idField, id, dataObj, extra = {}) {
  const json = JSON.stringify(dataObj);
  const fields = Object.keys(extra).concat(["data"]);
  const values = Object.values(extra).concat([json]);
  const placeholders = fields.map(() => "?").join(", ");
  const updateSet = fields.map(field => `${field} = ?`).join(", ");

  db.prepare(
    `INSERT INTO ${table} (${idField}, ${fields.join(", ")}) VALUES (?, ${placeholders})
     ON CONFLICT(${idField}) DO UPDATE SET ${updateSet}`
  ).run(id, ...values, ...values);
}

module.exports = {
  getData,
  saveData,
  db
};
