const BOT_URL = process.env.BOT_URL ?? "http://localhost:3001";
const REQUEST_TIMEOUT_MS = Number(process.env.REVIEW_REQUEST_TIMEOUT_MS) || 30000;

export async function requestReview(url: string): Promise<void> {
    const res = await fetch(`${BOT_URL}/review`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ url }),
        signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
    if (!res.ok)
        throw new Error(`reviewer bot responded ${res.status}`);
}
