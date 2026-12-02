import type { FastifyInstance } from "fastify";
import { z } from "zod";
import { REPORT_RATE_MAX, REPORT_RATE_WINDOW } from "../config.ts";
import type { DB } from "../db.ts";
import { ReportError, createReport } from "../domain/reports.ts";
import type { Reviewer } from "../reviewer/index.ts";
const Body = z.object({
  messageId: z.string().uuid(),
  reason: z.string().trim().min(1).max(200),
});
export function registerReportRoutes(
  app: FastifyInstance,
  db: DB,
  reviewer: Reviewer,
): void {
  app.post(
    "/api/reports",
    {
      config: {
        rateLimit: { max: REPORT_RATE_MAX, timeWindow: REPORT_RATE_WINDOW },
      },
    },
    (req, reply) => {
      const parsed = Body.safeParse(req.body);
      if (!parsed.success) {
        return reply.status(400).send({ error: "invalid_input" });
      }
      let reportId: string;
      try {
        reportId = createReport(
          db,
          parsed.data.messageId,
          parsed.data.reason,
        ).id;
      } catch (e) {
        if (e instanceof ReportError) {
          return reply.status(404).send({ error: e.code });
        }
        throw e;
      }
      const queued = reviewer.enqueueReview(parsed.data.messageId);
      return reply.status(202).send({ reportId, queued });
    },
  );
  app.get("/api/review/status", () => reviewer.stats());
}
