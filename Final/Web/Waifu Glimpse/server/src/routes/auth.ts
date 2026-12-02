import { Router, type Response } from "express";
import * as users from "../database/users";
import { hashPassword, verifyPassword } from "../auth/password";
import { startSession, endSession } from "../auth/session";
export const authRouter = Router();

interface FormValues {
    username?: string;
}

function renderAuth(res: Response, view: "register" | "login", form: FormValues, error: string | null): void {
    res.render("layout", {
        title: `${view === "register" ? "Register" : "Sign in"} · WaifuGlimpse`,
        page: view,
        pageCss: "auth",
        body: `pages/${view}`,
        form,
        error,
    });
}

function validateCredentials(username: string, password: string): string | null {
    if (!/^[a-zA-Z0-9_]{3,20}$/.test(username)) {
        return "Username must be 3–20 characters: letters, numbers, or underscores.";
    }
    if (password.length < 8)
        return "Password must be at least 8 characters.";
    if (password.length > 200)
        return "Password must be at most 200 characters.";
    return null;
}

authRouter.get("/register", (_req, res) => {
    if (res.locals.user)
        return res.redirect("/dashboard");
    renderAuth(res, "register", {}, null);
});

authRouter.post("/register", (req, res) => {
    const username = String(req.body.username ?? "").trim();
    const password = String(req.body.password ?? "");
    const error = validateCredentials(username, password);
    if (error)
        return renderAuth(res, "register", { username }, error);
    try {
        const id = users.create(username, hashPassword(password));
        startSession(res, id);
        res.redirect("/dashboard");
    }
    catch (e) {
        if (e instanceof Error && (e as {
            code?: string;
        }).code === "SQLITE_CONSTRAINT_UNIQUE") {
            return renderAuth(res, "register", { username }, "That username is already taken.");
        }
        throw e;
    }
});

authRouter.get("/login", (_req, res) => {
    if (res.locals.user)
        return res.redirect("/dashboard");
    renderAuth(res, "login", {}, null);
});

authRouter.post("/login", (req, res) => {
    const username = String(req.body.username ?? "").trim();
    const password = String(req.body.password ?? "");
    const user = users.findByUsername(username);
    if (!user || !verifyPassword(password, user.password_hash)) {
        return renderAuth(res, "login", { username }, "Incorrect username or password.");
    }
    startSession(res, user.id);
    res.redirect("/dashboard");
});

authRouter.post("/logout", (req, res) => {
    endSession(req, res);
    res.redirect("/");
});
