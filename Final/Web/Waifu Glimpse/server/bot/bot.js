const { chromium } = require("playwright");
const CHALLENGE_ORIGIN = process.env.CHALLENGE_ORIGIN || "http://localhost:3000";
const REVIEWER_USERNAME = process.env.REVIEWER_USERNAME || "reviewer";
const REVIEWER_PASSWORD = process.env.REVIEWER_PASSWORD || "";
const NAV_TIMEOUT = Number(process.env.REVIEW_NAV_TIMEOUT_MS) || 10000;
const REVIEW_WAIT = Number(process.env.REVIEW_WAIT_MS) || 6000;
function escapeRegExp(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
const URL_REGEX = new RegExp(process.env.REVIEW_URL_REGEX || `^${escapeRegExp(CHALLENGE_ORIGIN)}/u/[A-Za-z0-9_]+$`);
function isAllowed(url) {
    return URL_REGEX.test(url);
}
async function review(targetUrl) {
    const browser = await chromium.launch({
        headless: true,
        args: ["--no-sandbox", "--disable-dev-shm-usage"],
    });
    try {
        const context = await browser.newContext();
        // the reviewer only browses the challenge: anything else (Google Fonts, a player's own host)
        // is cut off at once, or an isolated network leaves it hanging past the navigation timeout
        await context.route((url) => url.origin !== new URL(CHALLENGE_ORIGIN).origin, (route) => route.abort());
        const page = await context.newPage();
        page.setDefaultTimeout(NAV_TIMEOUT);
        await page.goto(`${CHALLENGE_ORIGIN}/login`, { waitUntil: "domcontentloaded" });
        await page.fill("#username", REVIEWER_USERNAME);
        await page.fill("#password", REVIEWER_PASSWORD);
        await Promise.all([
            page.waitForURL("**/dashboard", { timeout: NAV_TIMEOUT }),
            page.click('button[type="submit"]'),
        ]);
        await page.goto(targetUrl, { waitUntil: "load" });
        await page.waitForTimeout(REVIEW_WAIT);
        const title = await page.title();
        await context.close();
        return title;
    }
    finally {
        await browser.close();
    }
}
module.exports = { review, isAllowed, CHALLENGE_ORIGIN };
