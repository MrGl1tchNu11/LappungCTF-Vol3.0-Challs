import { Router, type Response } from "express";
import { timingSafeEqual } from "node:crypto";

export const flagRouter = Router();
const REVIEW_SECRET = process.env.REVIEW_SECRET ?? "";
const FLAG = process.env.FLAG ?? "";

function matches(submitted: string): boolean {
    if (!REVIEW_SECRET)
        return false;
    const a = Buffer.from(submitted);
    const b = Buffer.from(REVIEW_SECRET);
    return a.length === b.length && timingSafeEqual(a, b);
}

function renderFlag(res: Response, opts: {
    flag?: string | null;
    error?: string | null;
    value?: string;
}): void {
    res.render("layout", {
        title: "Verification · WaifuGlimpse",
        page: "",
        pageCss: "flag",
        body: "pages/flag",
        flag: opts.flag ?? null,
        error: opts.error ?? null,
        value: opts.value ?? "",
    });
}

flagRouter.get("/flag", (_req, res) => {
    renderFlag(res, {});
});

flagRouter.post("/flag", (req, res) => {
    const value = String(req.body.value ?? "").trim();
    if (!value) {
        return renderFlag(res, { error: "Enter the verification value.", value });
    }
    if (!matches(value)) {
        return renderFlag(res, { error: "That verification value is not correct.", value });
    }
    if (!FLAG) {
        return renderFlag(res, { error: "Flag is not configured on the server.", value });
    }
    renderFlag(res, { flag: FLAG });
});
