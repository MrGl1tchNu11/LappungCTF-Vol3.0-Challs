import { mkdirSync } from "node:fs";
import { dirname } from "node:path";
import Database from "better-sqlite3";
import { DB_PATH } from "./config.ts";
export type DB = Database.Database;
export function initSchema(db: DB): void {
  db.exec(`
    CREATE TABLE IF NOT EXISTS messages (
      id         TEXT PRIMARY KEY,
      recipient  TEXT NOT NULL,
      body       TEXT NOT NULL,
      category   TEXT NOT NULL,
      pseudonym  TEXT,
      status     TEXT NOT NULL,
      is_target  INTEGER NOT NULL DEFAULT 0,
      created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_messages_status_created
      ON messages(status, created_at);
    CREATE INDEX IF NOT EXISTS idx_messages_recipient
      ON messages(recipient COLLATE NOCASE);

    CREATE TABLE IF NOT EXISTS reports (
      id         TEXT PRIMARY KEY,
      message_id TEXT NOT NULL REFERENCES messages(id),
      reason     TEXT NOT NULL,
      status     TEXT NOT NULL,
      created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_reports_message ON reports(message_id);

    CREATE TABLE IF NOT EXISTS moderation_events (
      id          TEXT PRIMARY KEY,
      message_id  TEXT NOT NULL REFERENCES messages(id),
      report_id   TEXT REFERENCES reports(id),
      from_status TEXT,
      to_status   TEXT NOT NULL,
      actor       TEXT NOT NULL,
      created_at  TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_modevents_message
      ON moderation_events(message_id);
  `);
}
let instance: DB | null = null;
export function getDb(): DB {
  if (instance) return instance;
  mkdirSync(dirname(DB_PATH), { recursive: true });
  const db = new Database(DB_PATH);
  db.pragma("journal_mode = WAL");
  db.pragma("foreign_keys = ON");
  initSchema(db);
  instance = db;
  return db;
}
export function openTestDb(): DB {
  const db = new Database(":memory:");
  db.pragma("foreign_keys = ON");
  initSchema(db);
  return db;
}
