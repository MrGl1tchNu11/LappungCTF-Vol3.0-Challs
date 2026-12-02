import type { FastifyInstance } from "fastify";
import { z } from "zod";
import type { DB } from "../db.ts";
import {
  CATEGORIES,
  createMessage,
  getPublicById,
  listPublic,
  toPublic,
} from "../domain/messages.ts";
const SubmitBody = z.object({
  recipient: z.string().trim().min(1).max(40),
  body: z.string().trim().min(1).max(2000),
  category: z.enum(CATEGORIES),
  pseudonym: z.string().trim().max(40).optional(),
});
const ListQuery = z.object({
  recipient: z.string().trim().max(80).optional(),
  limit: z.coerce.number().int().min(1).max(100).optional(),
  offset: z.coerce.number().int().min(0).optional(),
});
const Params = z.object({ id: z.string().uuid() });
export function registerMessageRoutes(app: FastifyInstance, db: DB): void {
  app.post("/api/messages", (req, reply) => {
    const parsed = SubmitBody.safeParse(req.body);
    if (!parsed.success) {
      return reply
        .status(400)
        .send({ error: "invalid_input", details: parsed.error.flatten() });
    }
    const { recipient, body, category, pseudonym } = parsed.data;
    const msg = createMessage(db, {
      recipient,
      body,
      category,
      pseudonym: pseudonym || null,
    });
    return reply.status(201).send(toPublic(msg));
  });
  app.get("/api/messages", (req, reply) => {
    const parsed = ListQuery.safeParse(req.query);
    if (!parsed.success)
      return reply.status(400).send({ error: "invalid_query" });
    return { items: listPublic(db, parsed.data) };
  });
  app.get("/api/messages/:id", (req, reply) => {
    const parsed = Params.safeParse(req.params);
    if (!parsed.success) return reply.status(404).send({ error: "not_found" });
    const msg = getPublicById(db, parsed.data.id);
    if (!msg) return reply.status(404).send({ error: "not_found" });
    return msg;
  });
}
