import { resolve } from "node:path";
export const DATA_DIR = process.env.DATA_DIR ?? resolve(process.cwd(), "data");
export const DB_PATH =
  process.env.DB_PATH ?? resolve(DATA_DIR, "sisakata.sqlite");
export const HOST = process.env.API_HOST ?? "0.0.0.0";
export const PORT = Number(process.env.API_PORT ?? "8080");
export const STATIC_DIR = process.env.STATIC_DIR;
export const BODY_LIMIT = Number(process.env.BODY_LIMIT ?? String(32 * 1024));
export const FLAG = process.env.GZCTF_FLAG ?? "LappungCTF{local_flag_not_set}";
export const APP_ORIGIN = process.env.APP_ORIGIN ?? "http://localhost:3000";
export const REVIEW_CONCURRENCY = Number(process.env.REVIEW_CONCURRENCY ?? "1");
export const REVIEW_MAX_PENDING = Number(
  process.env.REVIEW_MAX_PENDING ?? "20",
);
export const REVIEW_NAV_TIMEOUT_MS = Number(
  process.env.REVIEW_NAV_TIMEOUT_MS ?? "10000",
);
export const REVIEW_DWELL_MS = Number(process.env.REVIEW_DWELL_MS ?? "3000");
export const REVIEWER_HEADLESS = process.env.REVIEWER_HEADLESS !== "false";
export const REPORT_RATE_MAX = Number(process.env.REPORT_RATE_MAX ?? "5");
export const REPORT_RATE_WINDOW = process.env.REPORT_RATE_WINDOW ?? "1 minute";
