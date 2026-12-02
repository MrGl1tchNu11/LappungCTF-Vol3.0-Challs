const path = require("node:path");
try {
    process.loadEnvFile(path.join(__dirname, "..", ".env"));
}
catch {
}
const express = require("express");
const rateLimit = require("express-rate-limit");
const { review, isAllowed } = require("./bot");
process.on("unhandledRejection", (err) => {
    console.error("[bot] unhandledRejection:", err && err.message ? err.message : err);
});
const app = express();
app.use(express.json());
const PORT = Number(process.env.BOT_PORT) || 3001;
const WINDOW = Number(process.env.REVIEW_RATELIMIT_WINDOW_MS) || 60000;
const MAX = Number(process.env.REVIEW_RATELIMIT_MAX) || 5;
app.use(rateLimit({
    windowMs: WINDOW,
    limit: MAX,
    standardHeaders: true,
    legacyHeaders: false,
    message: { error: "too many review requests" },
}));
app.get("/healthz", (_req, res) => res.json({ status: "ok" }));
app.post("/review", async (req, res) => {
    const url = typeof req.body?.url === "string" ? req.body.url : "";
    if (!url)
        return res.status(400).json({ error: "url required" });
    if (!isAllowed(url))
        return res.status(422).json({ error: "url not allowed" });
    try {
        console.log(`[bot] reviewing ${url}`);
        const title = await review(url);
        console.log(`[bot] done ${url} (loaded: ${title})`);
        res.json({ status: "reviewed" });
    }
    catch (err) {
        console.error(`[bot] review failed for ${url}: ${err.message}`);
        res.status(500).json({ error: "review failed" });
    }
});
app.listen(PORT, () => console.log(`WaifuGlimpse reviewer bot listening on :${PORT}`));
