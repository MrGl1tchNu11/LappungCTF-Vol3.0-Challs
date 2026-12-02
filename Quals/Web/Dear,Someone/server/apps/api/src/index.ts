import cookie from "@fastify/cookie";
import rateLimit from "@fastify/rate-limit";
import fastifyStatic from "@fastify/static";
import Fastify from "fastify";
import { BODY_LIMIT, HOST, PORT, STATIC_DIR } from "./config.ts";
import { getDb } from "./db.ts";
import { closeBrowser } from "./reviewer/browser.ts";
import { Reviewer } from "./reviewer/index.ts";
import { registerHistoryRoutes } from "./routes/history.ts";
import { registerMessageRoutes } from "./routes/messages.ts";
import { registerReportRoutes } from "./routes/reports.ts";
import { registerReviewRoutes } from "./routes/review.ts";
import { seedIfEmpty, seedTargetIfMissing } from "./seed.ts";
const app = Fastify({ logger: true, bodyLimit: BODY_LIMIT });
const db = getDb();
const reviewer = new Reviewer();
await app.register(cookie);
await app.register(rateLimit, { global: false });
app.get("/api/health", async () => ({ status: "ok" }));
registerMessageRoutes(app, db);
registerReportRoutes(app, db, reviewer);
registerReviewRoutes(app, db);
registerHistoryRoutes(app, db);
if (STATIC_DIR) {
  await app.register(fastifyStatic, { root: STATIC_DIR, wildcard: false });
  app.setNotFoundHandler((req, reply) => {
    if (req.method === "GET" && !req.url.startsWith("/api/")) {
      return reply.sendFile("index.html");
    }
    return reply.status(404).send({ error: "not_found" });
  });
}
const seeded = seedIfEmpty(db);
if (seeded > 0) app.log.info(`seeded ${seeded} ordinary messages`);
seedTargetIfMissing(db);
for (const sig of ["SIGINT", "SIGTERM"] as const) {
  process.on(sig, () => {
    void closeBrowser().finally(() => process.exit(0));
  });
}
app.listen({ host: HOST, port: PORT }).catch((err: unknown) => {
  app.log.error(err);
  process.exit(1);
});
