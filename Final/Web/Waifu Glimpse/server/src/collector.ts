interface Bucket {
    hits: Map<string, string>;
    createdAt: number;
}

const buckets = new Map<string, Bucket>();
const MAX_BUCKETS = 500;
const TTL_MS = 30 * 60 * 1000;

function prune(): void {
    const now = Date.now();
    for (const [token, b] of buckets) {
        if (now - b.createdAt > TTL_MS)
            buckets.delete(token);
    }

    while (buckets.size > MAX_BUCKETS) {
        const oldest = buckets.keys().next().value;
        if (oldest === undefined)
            break;
        buckets.delete(oldest);
    }
}

export function record(token: string, position: string, char: string): void {
    let bucket = buckets.get(token);
    if (!bucket) {
        prune();
        bucket = { hits: new Map(), createdAt: Date.now() };
        buckets.set(token, bucket);
    }
    bucket.hits.set(position, char);
}

export function getHits(token: string): Record<string, string> {
    const bucket = buckets.get(token);
    return bucket ? Object.fromEntries(bucket.hits) : {};
}
