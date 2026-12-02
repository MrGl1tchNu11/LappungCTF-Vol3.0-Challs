import { randomUUID } from "node:crypto";
import type { DB } from "../db.ts";
export const CATEGORIES = [
  "confession",
  "apology",
  "gratitude",
  "goodbye",
  "regret",
  "longing",
  "hope",
  "other",
] as const;
export type Category = (typeof CATEGORIES)[number];
export const STATUSES = [
  "SUBMITTED",
  "PUBLISHED",
  "REPORTED",
  "QUARANTINED",
  "REMOVED",
  "PURGED",
] as const;
export type Status = (typeof STATUSES)[number];
const TRANSITIONS: Record<Status, readonly Status[]> = {
  SUBMITTED: ["PUBLISHED"],
  PUBLISHED: ["REPORTED"],
  REPORTED: ["QUARANTINED", "PUBLISHED"],
  QUARANTINED: ["REMOVED", "PUBLISHED"],
  REMOVED: ["PURGED"],
  PURGED: [],
};
export function canTransition(from: Status, to: Status): boolean {
  return TRANSITIONS[from].includes(to);
}
export class TransitionError extends Error {
  constructor(
    readonly from: Status,
    readonly to: Status,
  ) {
    super(`illegal transition ${from} -> ${to}`);
    this.name = "TransitionError";
  }
}
export type Message = {
  id: string;
  recipient: string;
  body: string;
  category: Category;
  pseudonym: string | null;
  status: Status;
  isTarget: boolean;
  createdAt: string;
};
export type PublicMessage = Omit<Message, "status" | "isTarget">;
type Row = {
  id: string;
  recipient: string;
  body: string;
  category: string;
  pseudonym: string | null;
  status: string;
  is_target: number;
  created_at: string;
};
function toMessage(r: Row): Message {
  return {
    id: r.id,
    recipient: r.recipient,
    body: r.body,
    category: r.category as Category,
    pseudonym: r.pseudonym,
    status: r.status as Status,
    isTarget: r.is_target === 1,
    createdAt: r.created_at,
  };
}
export function toPublic(m: Message): PublicMessage {
  const { status: _s, isTarget: _t, ...pub } = m;
  return pub;
}
export type NewMessage = {
  recipient: string;
  body: string;
  category: Category;
  pseudonym?: string | null;
  status?: Status;
  isTarget?: boolean;
};
export function createMessage(db: DB, input: NewMessage): Message {
  const id = randomUUID();
  const createdAt = new Date().toISOString();
  const status: Status = input.status ?? "PUBLISHED";
  db.prepare(`INSERT INTO messages (id, recipient, body, category, pseudonym, status, is_target, created_at)
     VALUES (@id, @recipient, @body, @category, @pseudonym, @status, @isTarget, @createdAt)`).run(
    {
      id,
      recipient: input.recipient,
      body: input.body,
      category: input.category,
      pseudonym: input.pseudonym ?? null,
      status,
      isTarget: input.isTarget ? 1 : 0,
      createdAt,
    },
  );
  recordEvent(db, { messageId: id, from: null, to: status, actor: "system" });
  const created = getById(db, id);
  if (!created) throw new Error("insert failed");
  return created;
}
export function getById(db: DB, id: string): Message | undefined {
  const row = db.prepare("SELECT * FROM messages WHERE id = ?").get(id) as
    | Row
    | undefined;
  return row ? toMessage(row) : undefined;
}
export function getPublicById(db: DB, id: string): PublicMessage | undefined {
  const m = getById(db, id);
  return m && m.status === "PUBLISHED" ? toPublic(m) : undefined;
}
const LIKE_SPECIAL = /[\\%_]/g;
export function listPublic(
  db: DB,
  opts: {
    recipient?: string;
    limit?: number;
    offset?: number;
  } = {},
): PublicMessage[] {
  const limit = Math.min(Math.max(opts.limit ?? 50, 1), 100);
  const offset = Math.max(opts.offset ?? 0, 0);
  const recipient = opts.recipient?.trim();
  let sql =
    "SELECT * FROM messages WHERE status = 'PUBLISHED' AND is_target = 0";
  const params: (string | number)[] = [];
  if (recipient) {
    const needle = `%${recipient.replace(LIKE_SPECIAL, "\\$&")}%`;
    sql += " AND recipient LIKE ? ESCAPE '\\' COLLATE NOCASE";
    params.push(needle);
  }
  sql += " ORDER BY created_at DESC LIMIT ? OFFSET ?";
  params.push(limit, offset);
  const rows = db.prepare(sql).all(...params) as Row[];
  return rows.map(toMessage).map(toPublic);
}
export type ModerationEntry = {
  messageId: string;
  recipient: string;
  fromStatus: Status | null;
  toStatus: Status;
  actor: string;
  createdAt: string;
};
export function listModerationHistory(db: DB, limit = 50): ModerationEntry[] {
  const n = Math.min(Math.max(limit, 1), 100);
  const rows = db
    .prepare(`SELECT e.message_id, m.recipient, e.from_status, e.to_status, e.actor, e.created_at
       FROM moderation_events e
       JOIN messages m ON m.id = e.message_id
       WHERE e.to_status IN ('QUARANTINED', 'REMOVED')
       ORDER BY e.created_at DESC, e.rowid DESC
       LIMIT ?`)
    .all(n) as {
    message_id: string;
    recipient: string;
    from_status: string | null;
    to_status: string;
    actor: string;
    created_at: string;
  }[];
  return rows.map((r) => ({
    messageId: r.message_id,
    recipient: r.recipient,
    fromStatus: r.from_status as Status | null,
    toStatus: r.to_status as Status,
    actor: r.actor,
    createdAt: r.created_at,
  }));
}
export function getForReview(db: DB, id: string): Message | undefined {
  const m = getById(db, id);
  if (!m || m.isTarget) return undefined;
  return m.status === "REPORTED" || m.status === "QUARANTINED" ? m : undefined;
}
export function transition(
  db: DB,
  id: string,
  to: Status,
  actor: string,
  reportId?: string | null,
): Message {
  const msg = getById(db, id);
  if (!msg) throw new Error("message not found");
  if (!canTransition(msg.status, to)) throw new TransitionError(msg.status, to);
  db.prepare("UPDATE messages SET status = ? WHERE id = ?").run(to, id);
  recordEvent(db, {
    messageId: id,
    reportId: reportId ?? null,
    from: msg.status,
    to,
    actor,
  });
  return { ...msg, status: to };
}
function recordEvent(
  db: DB,
  e: {
    messageId: string;
    reportId?: string | null;
    from: Status | null;
    to: Status;
    actor: string;
  },
): void {
  db.prepare(`INSERT INTO moderation_events (id, message_id, report_id, from_status, to_status, actor, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`).run(
    randomUUID(),
    e.messageId,
    e.reportId ?? null,
    e.from,
    e.to,
    e.actor,
    new Date().toISOString(),
  );
}
