import { Router, type Request, type Response, type NextFunction } from "express";
import * as collections from "../database/collections";
import { CHARACTERS, normalizeCharacterIds } from "../data/characters";
import type { SessionUser } from "../auth/session";
import { requireAuth } from "../auth/session";
import { render404 } from "../render";
import { requestReview } from "../review";
export const collectionsRouter = Router();

const HEX = /^#[0-9a-fA-F]{3,8}$/;
const MAX_CSS = 50000;
const CHALLENGE_ORIGIN = process.env.CHALLENGE_ORIGIN ?? "http://localhost:3000";

function currentUser(res: Response): SessionUser {
    return res.locals.user as SessionUser;
}

function ownedCollection(res: Response): collections.CollectionRow {
    return res.locals.collection as collections.CollectionRow;
}

function validateName(name: string): string | null {
    if (name.length === 0)
        return "Give your collection a name.";
    if (name.length > 60)
        return "Collection name must be at most 60 characters.";
    return null;
}

function safeHex(value: unknown, fallback: string): string {
    const s = String(value ?? "");
    return HEX.test(s) ? s : fallback;
}

function loadOwned(req: Request, res: Response, next: NextFunction): void {
    const id = Number(req.params.id);
    if (!Number.isInteger(id))
        return render404(res);
    const collection = collections.findOwned(id, currentUser(res).id);
    if (!collection)
        return render404(res);
    res.locals.collection = collection;
    next();
}

function renderForm(res: Response, opts: {
    heading: string;
    action: string;
    collection: collections.CollectionRow | null;
    selected: Set<string>;
    error: string | null;
}): void {
    res.render("layout", {
        title: `${opts.heading} · WaifuGlimpse`,
        page: "dashboard",
        pageCss: "collections",
        body: "pages/collection-form",
        characters: CHARACTERS,
        ...opts,
    });
}

collectionsRouter.get("/dashboard", requireAuth, (_req, res) => {
    res.render("layout", {
        title: "Dashboard · WaifuGlimpse",
        page: "dashboard",
        pageCss: "dashboard",
        body: "pages/dashboard",
        collections: collections.listByUser(currentUser(res).id),
    });
});

collectionsRouter.get("/collections/new", requireAuth, (_req, res) => {
    renderForm(res, {
        heading: "New collection",
        action: "/collections",
        collection: null,
        selected: new Set(),
        error: null,
    });
});

collectionsRouter.post("/collections", requireAuth, (req, res) => {
    const name = String(req.body.name ?? "").trim();
    const picked = normalizeCharacterIds(req.body.characters);
    const error = validateName(name);
    if (error) {
        return renderForm(res, {
            heading: "New collection",
            action: "/collections",
            collection: null,
            selected: new Set(picked),
            error,
        });
    }
    const id = collections.create(currentUser(res).id, name);
    collections.setCharacters(id, picked);
    res.redirect(`/collections/${id}`);
});

collectionsRouter.get("/collections/:id", requireAuth, loadOwned, (req, res) => {
    const collection = ownedCollection(res);
    res.render("layout", {
        title: `${collection.name} · WaifuGlimpse`,
        page: "dashboard",
        pageCss: "collections",
        body: "pages/collection-view",
        collection,
        characters: collections.getCharacters(collection.id),
        ownerName: currentUser(res).username,
        review: typeof req.query.review === "string" ? req.query.review : null,
    });
});

collectionsRouter.get("/collections/:id/edit", requireAuth, loadOwned, (_req, res) => {
    const collection = ownedCollection(res);
    renderForm(res, {
        heading: "Edit collection",
        action: `/collections/${collection.id}`,
        collection,
        selected: new Set(collections.getCharacterIds(collection.id)),
        error: null,
    });
});

collectionsRouter.post("/collections/:id", requireAuth, loadOwned, (req, res) => {
    const collection = ownedCollection(res);
    const name = String(req.body.name ?? "").trim();
    const picked = normalizeCharacterIds(req.body.characters);
    const error = validateName(name);
    if (error) {
        return renderForm(res, {
            heading: "Edit collection",
            action: `/collections/${collection.id}`,
            collection,
            selected: new Set(picked),
            error,
        });
    }
    collections.rename(collection.id, name);
    collections.setCharacters(collection.id, picked);
    res.redirect(`/collections/${collection.id}`);
});

collectionsRouter.get("/collections/:id/appearance", requireAuth, loadOwned, (req, res) => {
    const collection = ownedCollection(res);
    res.render("layout", {
        title: `Appearance · WaifuGlimpse`,
        page: "dashboard",
        pageCss: "collections",
        body: "pages/appearance",
        collection,
        saved: req.query.saved === "1",
    });
});

collectionsRouter.post("/collections/:id/appearance", requireAuth, loadOwned, (req, res) => {
    const collection = ownedCollection(res);
    const accent = safeHex(req.body.accent_color, "#f092ec");
    const bg = safeHex(req.body.bg_color, "#ffffff");
    const css = String(req.body.custom_css ?? "").slice(0, MAX_CSS);
    collections.updateAppearance(collection.id, accent, bg, css);
    res.redirect(`/collections/${collection.id}/appearance?saved=1`);
});

collectionsRouter.get("/collections/:id/preview", requireAuth, loadOwned, (_req, res) => {
    const collection = ownedCollection(res);
    res.render("pages/profile", {
        collection,
        characters: collections.getCharacters(collection.id),
        ownerName: currentUser(res).username,
        isPreview: true,
        reviewerSecret: null,
    });
});

collectionsRouter.post("/collections/:id/publish", requireAuth, loadOwned, (_req, res) => {
    const collection = ownedCollection(res);
    collections.publish(collection.id, currentUser(res).id);
    res.redirect(`/collections/${collection.id}`);
});

collectionsRouter.post("/collections/:id/unpublish", requireAuth, loadOwned, (_req, res) => {
    const collection = ownedCollection(res);
    collections.unpublish(collection.id);
    res.redirect(`/collections/${collection.id}`);
});

collectionsRouter.post("/collections/:id/submit-review", requireAuth, loadOwned, async (_req, res) => {
    const collection = ownedCollection(res);
    if (!collection.published) {
        res.redirect(`/collections/${collection.id}`);
        return;
    }

    const target = `${CHALLENGE_ORIGIN}/u/${encodeURIComponent(currentUser(res).username)}`;

    try {
        await requestReview(target);
        res.redirect(`/collections/${collection.id}?review=sent`);
    }
    catch {
        res.redirect(`/collections/${collection.id}?review=error`);
    }
});

collectionsRouter.post("/collections/:id/delete", requireAuth, loadOwned, (_req, res) => {
    collections.remove(ownedCollection(res).id);
    res.redirect("/dashboard");
});
