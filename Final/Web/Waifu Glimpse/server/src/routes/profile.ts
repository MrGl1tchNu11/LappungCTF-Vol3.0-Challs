import { Router, type Response } from "express";
import * as collections from "../database/collections";
import * as users from "../database/users";
import type { SessionUser } from "../auth/session";
export const profileRouter = Router();

const REVIEWER_USERNAME = process.env.REVIEWER_USERNAME ?? "reviewer";
const REVIEW_SECRET = process.env.REVIEW_SECRET ?? "";

function renderMissing(res: Response, heading: string, message: string): void {
    res.status(404).render("layout", {
        title: `${heading} · WaifuGlimpse`,
        page: "",
        pageCss: null,
        body: "pages/profile-missing",
        heading,
        message,
    });
}

const HEX = /^#[0-9a-fA-F]{3,8}$/;
function buildStylesheet(c: collections.CollectionRow): string {
    const accent = HEX.test(c.accent_color) ? c.accent_color : "#f092ec";
    const bg = HEX.test(c.bg_color) ? c.bg_color : "#ffffff";
    return `:root{--profile-accent:${accent};--profile-bg:${bg};}\n${c.custom_css}`;
}

profileRouter.get("/collections/:id/style.css", (req, res) => {
    const id = Number(req.params.id);
    const collection = Number.isInteger(id) ? collections.findById(id) : undefined;
    res.type("css");
    res.setHeader("Cache-Control", "no-store");
    if (!collection) {
        res.status(404).send("/* collection not found */");
        return;
    }
    res.send(buildStylesheet(collection));
});

profileRouter.get("/u/:username", (req, res) => {
    const user = users.findByUsername(req.params.username);
    if (!user) {
        return renderMissing(res, "Profile not found", "We couldn’t find a profile at that address.");
    }
    const collection = collections.findPublishedByUser(user.id);
    if (!collection) {
        return renderMissing(res, "No public profile", `${user.username} hasn’t published a profile yet.`);
    }
    const viewer = res.locals.user as SessionUser | null;
    const isReviewer = viewer != null && viewer.username === REVIEWER_USERNAME;
    res.render("pages/profile", {
        collection,
        characters: collections.getCharacters(collection.id),
        ownerName: user.username,
        isPreview: false,
        reviewerSecret: isReviewer ? REVIEW_SECRET : null,
    });
});
