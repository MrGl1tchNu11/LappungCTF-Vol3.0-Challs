import "./env";
import path from "node:path";
import express from "express";
import { authRouter } from "./routes/auth";
import { collectionsRouter } from "./routes/collections";
import { profileRouter } from "./routes/profile";
import { collectorRouter } from "./routes/collector";
import { flagRouter } from "./routes/flag";
import { attachUser } from "./auth/session";
import { render404 } from "./render";
import { seedReviewer } from "./seed";

seedReviewer();
const app = express();
const PORT = Number(process.env.PORT) || 3000;

app.set("view engine", "ejs");
app.set("views", path.join(__dirname, "views"));
app.use(express.static(path.join(__dirname, "public")));
app.use(express.urlencoded({ extended: false }));
app.use(attachUser);
app.get("/", (_req, res) => {
    res.render("layout", {
        title: "WaifuGlimpse · collect and share anime characters",
        page: "home",
        pageCss: "landing",
        body: "pages/landing",
    });
});
app.get("/healthz", (_req, res) => {
    res.json({ status: "ok" });
});
app.use(authRouter);
app.use(collectorRouter);
app.use(flagRouter);
app.use(profileRouter);
app.use(collectionsRouter);
app.use((_req, res) => render404(res));
app.listen(PORT, () => {
    console.log(`WaifuGlimpse listening on http://localhost:${PORT}`);
});
