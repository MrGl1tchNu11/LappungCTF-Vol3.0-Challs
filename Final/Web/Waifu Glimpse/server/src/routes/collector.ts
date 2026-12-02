import { Router } from "express";
import { record, getHits } from "../collector";

export const collectorRouter = Router();

const TOKEN_RE = /^[A-Za-z0-9_-]{1,64}$/;
const FIELD_RE = /^[A-Za-z0-9]{1,8}$/;

collectorRouter.get("/collect/:token/log", (req, res) => {
    const token = req.params.token;
    if (!TOKEN_RE.test(token)) {
        res.status(400).json({ error: "invalid token" });
        return;
    }
    res.setHeader("Cache-Control", "no-store").json({ token, hits: getHits(token) });
});

collectorRouter.get("/collect/:token", (req, res) => {
    const token = req.params.token;
    const p = String(req.query.p ?? "");
    const c = String(req.query.c ?? "");
    if (TOKEN_RE.test(token) && FIELD_RE.test(p) && FIELD_RE.test(c)) {
        record(token, p, c);
    }
    res.type("font/woff2").setHeader("Cache-Control", "no-store").status(200).end();
});
