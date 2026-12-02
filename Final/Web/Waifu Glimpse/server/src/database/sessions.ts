import { db } from "./db";
export interface SessionRow {
    id: string;
    user_id: number;
    created_at: string;
    expires_at: string;
}
const insertStmt = db.prepare("INSERT INTO sessions (id, user_id, expires_at) VALUES (?, ?, datetime('now', ?))");
const getValidStmt = db.prepare("SELECT * FROM sessions WHERE id = ? AND expires_at > datetime('now')");
const removeStmt = db.prepare("DELETE FROM sessions WHERE id = ?");

export function create(id: string, userId: number, ttl: string): void {
    insertStmt.run(id, userId, ttl);
}

export function getValid(id: string): SessionRow | undefined {
    return getValidStmt.get(id) as SessionRow | undefined;
}

export function remove(id: string): void {
    removeStmt.run(id);
}
