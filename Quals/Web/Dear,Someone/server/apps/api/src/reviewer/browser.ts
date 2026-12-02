import { type Browser, chromium } from "playwright";
import {
  APP_ORIGIN,
  REVIEWER_HEADLESS,
  REVIEW_DWELL_MS,
  REVIEW_NAV_TIMEOUT_MS,
} from "../config.ts";
import { REVIEWER_COOKIE } from "./session.ts";
export type Visitor = (path: string, sessionToken: string) => Promise<void>;
const LAUNCH_ARGS = [
  "--no-sandbox",
  "--disable-setuid-sandbox",
  "--disable-dev-shm-usage",
  "--disable-gpu",
  "--disable-default-apps",
  "--disable-translate",
  "--disable-software-rasterizer",
];
let browser: Browser | null = null;
async function getBrowser(): Promise<Browser> {
  if (browser?.isConnected()) return browser;
  browser = await chromium.launch({
    headless: REVIEWER_HEADLESS,
    args: LAUNCH_ARGS,
    channel: undefined,
  });
  return browser;
}
export const playwrightVisitor: Visitor = async (path, sessionToken) => {
  const url = new URL(path, APP_ORIGIN);
  if (url.origin !== new URL(APP_ORIGIN).origin) {
    throw new Error(`refusing off-origin visit: ${url.origin}`);
  }
  const context = await (await getBrowser()).newContext({
    ignoreHTTPSErrors: true,
  });
  try {
    await context.addCookies([
      {
        name: REVIEWER_COOKIE,
        value: sessionToken,
        url: APP_ORIGIN,
        httpOnly: true,
        sameSite: "Lax",
      },
    ]);
    const page = await context.newPage();
    await page.goto(url.toString(), {
      waitUntil: "load",
      timeout: REVIEW_NAV_TIMEOUT_MS,
    });
    await page.waitForTimeout(REVIEW_DWELL_MS);
  } finally {
    await context.close();
  }
};
export async function closeBrowser(): Promise<void> {
  if (browser) {
    await browser.close();
    browser = null;
  }
}
