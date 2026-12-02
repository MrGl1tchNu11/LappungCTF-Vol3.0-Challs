import { db } from "./db";
export interface UserRow {
    id: number;
    username: string;
    password_hash: string;
    created_at: string;
}
const insertStmt = db.prepare("INSERT INTO users (username, password_hash) VALUES (?, ?)");
const byUsernameStmt = db.prepare("SELECT * FROM users WHERE username = ?");
const byIdStmt = db.prepare("SELECT * FROM users WHERE id = ?");

export function create(username: string, passwordHash: string): number {
    const info = insertStmt.run(username, passwordHash);
    return Number(info.lastInsertRowid);
}

export function findByUsername(username: string): UserRow | undefined {
    return byUsernameStmt.get(username) as UserRow | undefined;
}

export function findById(id: number): UserRow | undefined {
    return byIdStmt.get(id) as UserRow | undefined;
}
