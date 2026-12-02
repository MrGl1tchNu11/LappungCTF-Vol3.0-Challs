import { randomUUID } from "node:crypto";
import type { DB } from "../db.ts";
import { type Status, getById, transition } from "./messages.ts";
export type Report = {
  id: string;
  messageId: string;
  reason: string;
  status: string;
  createdAt: string;
};
export class ReportError extends Error {
  constructor(
    message: string,
    readonly code: "not_found" | "not_reportable",
  ) {
    super(message);
    this.name = "ReportError";
  }
}
export function createReport(
  db: DB,
  messageId: string,
  reason: string,
): Report {
  const msg = getById(db, messageId);
  if (!msg) throw new ReportError("message not found", "not_found");
  if (msg.status === "PUBLISHED" && !msg.isTarget) {
    transition(db, messageId, "REPORTED", "reporter");
  } else if (msg.status !== "REPORTED") {
    throw new ReportError("message not reportable", "not_reportable");
  }
  const report: Report = {
    id: randomUUID(),
    messageId,
    reason,
    status: "OPEN",
    createdAt: new Date().toISOString(),
  };
  db.prepare(
    "INSERT INTO reports (id, message_id, reason, status, created_at) VALUES (?, ?, ?, ?, ?)",
  ).run(
    report.id,
    report.messageId,
    report.reason,
    report.status,
    report.createdAt,
  );
  return report;
}
export type ResolveAction = "dismiss" | "uphold";
export type OpenReport = {
  reportId: string;
  messageId: string;
  recipient: string;
  reason: string;
  createdAt: string;
};
export function listOpenReports(db: DB): OpenReport[] {
  const rows = db
    .prepare(`SELECT r.id, r.message_id, r.reason, r.created_at, m.recipient
       FROM reports r JOIN messages m ON m.id = r.message_id
       WHERE r.status = 'OPEN'
       ORDER BY r.created_at DESC, r.rowid DESC`)
    .all() as {
    id: string;
    message_id: string;
    reason: string;
    created_at: string;
    recipient: string;
  }[];
  return rows.map((r) => ({
    reportId: r.id,
    messageId: r.message_id,
    recipient: r.recipient,
    reason: r.reason,
    createdAt: r.created_at,
  }));
}
export function resolveReport(
  db: DB,
  reportId: string,
  messageId: string,
  action: ResolveAction,
): {
  messageStatus: Status;
} {
  const report = getReport(db, reportId);
  if (!report || report.status !== "OPEN") {
    throw new ReportError("no open report", "not_found");
  }
  const msg = getById(db, messageId);
  if (!msg) throw new ReportError("message not found", "not_found");
  const to: Status =
    action === "dismiss"
      ? "PUBLISHED"
      : msg.status === "REPORTED"
        ? "QUARANTINED"
        : "REMOVED";
  const updated = transition(db, messageId, to, "reviewer", reportId);
  db.prepare("UPDATE reports SET status = 'RESOLVED' WHERE id = ?").run(
    reportId,
  );
  return { messageStatus: updated.status };
}
export function getReport(db: DB, id: string): Report | undefined {
  const row = db.prepare("SELECT * FROM reports WHERE id = ?").get(id) as
    | {
        id: string;
        message_id: string;
        reason: string;
        status: string;
        created_at: string;
      }
    | undefined;
  return row
    ? {
        id: row.id,
        messageId: row.message_id,
        reason: row.reason,
        status: row.status,
        createdAt: row.created_at,
      }
    : undefined;
}
