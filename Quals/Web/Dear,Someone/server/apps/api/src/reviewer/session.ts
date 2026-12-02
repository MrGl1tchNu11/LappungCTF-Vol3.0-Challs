import { randomUUID } from "node:crypto";
export const REVIEWER_COOKIE = "sid";
const TTL_MS = 5 * 60 * 1000;
export type ReviewerSession = {
  token: string;
  role: "REVIEWER";
  createdAt: number;
};
const sessions = new Map<string, ReviewerSession>();
export function createReviewerSession(): ReviewerSession {
  const session: ReviewerSession = {
    token: randomUUID(),
    role: "REVIEWER",
    createdAt: Date.now(),
  };
  sessions.set(session.token, session);
  return session;
}
export function getReviewerSession(
  token: string | undefined,
): ReviewerSession | undefined {
  if (!token) return undefined;
  const session = sessions.get(token);
  if (!session) return undefined;
  if (Date.now() - session.createdAt > TTL_MS) {
    sessions.delete(token);
    return undefined;
  }
  return session;
}
export function revokeReviewerSession(token: string): void {
  sessions.delete(token);
}
