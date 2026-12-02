import type { FastifyInstance, FastifyReply, FastifyRequest } from "fastify";
import { z } from "zod";
import type { DB } from "../db.ts";
import { TransitionError, getForReview } from "../domain/messages.ts";
import {
  ReportError,
  listOpenReports,
  resolveReport,
} from "../domain/reports.ts";
import { REVIEWER_COOKIE, getReviewerSession } from "../reviewer/session.ts";
const Params = z.object({ id: z.string().uuid() });
const ResolveBody = z.object({
  reportId: z.string().uuid(),
  messageId: z.string().uuid(),
  action: z.enum(["dismiss", "uphold"]),
});
function isReviewer(req: FastifyRequest): boolean {
  return getReviewerSession(req.cookies[REVIEWER_COOKIE]) !== undefined;
}
function reviewerOnly(reply: FastifyReply) {
  return reply.status(401).send({ error: "reviewer_only" });
}
export function registerReviewRoutes(app: FastifyInstance, db: DB): void {
  app.get("/api/review/:id", (req, reply) => {
    if (!isReviewer(req)) return reviewerOnly(reply);
    const parsed = Params.safeParse(req.params);
    if (!parsed.success) return reply.status(404).send({ error: "not_found" });
    const msg = getForReview(db, parsed.data.id);
    if (!msg) return reply.status(404).send({ error: "not_found" });
    return {
      id: msg.id,
      recipient: msg.recipient,
      body: msg.body,
      category: msg.category,
      pseudonym: msg.pseudonym,
      status: msg.status,
      createdAt: msg.createdAt,
    };
  });
  app.get("/api/review/queue", (req, reply) => {
    if (!isReviewer(req)) return reviewerOnly(reply);
    return { reports: listOpenReports(db) };
  });
  app.post("/api/review/resolve", (req, reply) => {
    if (!isReviewer(req)) return reviewerOnly(reply);
    const parsed = ResolveBody.safeParse(req.body);
    if (!parsed.success) {
      return reply.status(400).send({ error: "invalid_input" });
    }
    try {
      const { messageStatus } = resolveReport(
        db,
        parsed.data.reportId,
        parsed.data.messageId,
        parsed.data.action,
      );
      return { ok: true, messageStatus };
    } catch (e) {
      if (e instanceof ReportError)
        return reply.status(404).send({ error: e.code });
      if (e instanceof TransitionError) {
        return reply.status(409).send({ error: "illegal_transition" });
      }
      throw e;
    }
  });
}
