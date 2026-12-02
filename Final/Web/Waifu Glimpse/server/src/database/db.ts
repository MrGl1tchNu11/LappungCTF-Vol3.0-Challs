import path from "node:path";
import fs from "node:fs";
import Database from "better-sqlite3";

const DB_PATH = process.env.DATABASE_PATH ?? path.join(process.cwd(), "database", "waifuglimpse.db");
fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });

export const db = new Database(DB_PATH);

db.pragma("journal_mode = WAL");
db.pragma("foreign_keys = ON");
db.exec(`
  CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
  );

  CREATE TABLE IF NOT EXISTS sessions (
    id         TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS collections (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    accent_color TEXT NOT NULL DEFAULT '#f092ec',
    bg_color     TEXT NOT NULL DEFAULT '#ffffff',
    custom_css   TEXT NOT NULL DEFAULT '',
    published    INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
  );

  -- character_id references the static catalogue in src/data/characters.ts, not a table.
  CREATE TABLE IF NOT EXISTS collection_characters (
    collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    character_id  TEXT NOT NULL,
    added_at      TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (collection_id, character_id)
  );
`);

function ensureColumn(table: string, column: string, decl: string): void {
  const columns = db.prepare(`PRAGMA table_info(${table})`).all() as {
    name: string;
  }[];
  if (!columns.some((c) => c.name === column)) {
    db.exec(`ALTER TABLE ${table} ADD COLUMN ${column} ${decl}`);
  }
}

ensureColumn("collections", "accent_color", "TEXT NOT NULL DEFAULT '#f092ec'");
ensureColumn("collections", "bg_color", "TEXT NOT NULL DEFAULT '#ffffff'");
ensureColumn("collections", "custom_css", "TEXT NOT NULL DEFAULT ''");
ensureColumn("collections", "published", "INTEGER NOT NULL DEFAULT 0");
