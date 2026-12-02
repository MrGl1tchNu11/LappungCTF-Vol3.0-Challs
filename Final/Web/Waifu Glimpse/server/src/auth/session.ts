import { randomBytes } from "node:crypto";
import type { Request, Response, NextFunction } from "express";
import * as sessions from "../database/sessions";
import * as users from "../database/users";
export interface SessionUser {
    id: number;
    username: string;
}

const COOKIE = "sid";
const TTL = "+7 days";
const COOKIE_MAX_AGE = 7 * 24 * 60 * 60 * 1000;

function readCookie(header: string | undefined, name: string): string | undefined {
    if (!header)
        return undefined;
    for (const part of header.split(";")) {
        const idx = part.indexOf("=");
        if (idx === -1)
            continue;
        if (part.slice(0, idx).trim() === name) {
            // a malformed value (sent by hand) is no session, not a server error
            try {
                return decodeURIComponent(part.slice(idx + 1).trim());
            }
            catch {
                return undefined;
            }
        }
    }
    return undefined;
}

export function startSession(res: Response, userId: number): void {
    const id = randomBytes(32).toString("hex");
    sessions.create(id, userId, TTL);
    res.cookie(COOKIE, id, {
        httpOnly: true,
        sameSite: "lax",
        path: "/",
        maxAge: COOKIE_MAX_AGE,
    });
}

export function endSession(req: Request, res: Response): void {
    const id = readCookie(req.headers.cookie, COOKIE);
    if (id)
        sessions.remove(id);
    res.clearCookie(COOKIE, { path: "/" });
}

export function attachUser(req: Request, res: Response, next: NextFunction): void {
    res.locals.user = null;
    const id = readCookie(req.headers.cookie, COOKIE);
    if (id) {
        const session = sessions.getValid(id);
        if (session) {
            const user = users.findById(session.user_id);
            if (user) {
                res.locals.user = { id: user.id, username: user.username } satisfies SessionUser;
            }
        }
    }
    next();
}

export function requireAuth(_req: Request, res: Response, next: NextFunction): void {
    if (!res.locals.user) {
        res.redirect("/login");
        return;
    }
    next();
}
