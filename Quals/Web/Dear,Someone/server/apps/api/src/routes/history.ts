import type { FastifyInstance } from "fastify";
import { z } from "zod";
import type { DB } from "../db.ts";
import { listModerationHistory } from "../domain/messages.ts";
const Query = z.object({
  limit: z.coerce.number().int().min(1).max(100).optional(),
});
export function registerHistoryRoutes(app: FastifyInstance, db: DB): void {
  app.get("/api/history", (req, reply) => {
    const parsed = Query.safeParse(req.query);
    if (!parsed.success)
      return reply.status(400).send({ error: "invalid_query" });
    return { entries: listModerationHistory(db, parsed.data.limit) };
  });
}
