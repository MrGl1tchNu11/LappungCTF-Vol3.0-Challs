export type Message = {
  id: string;
  recipient: string;
  body: string;
  category: string;
  pseudonym: string | null;
  createdAt: string;
};

export const CATEGORIES = [
  "confession",
  "apology",
  "gratitude",
  "goodbye",
  "regret",
  "longing",
  "hope",
  "other",
] as const;

export type Category = (typeof CATEGORIES)[number];
export type SubmitInput = {
  recipient: string;
  body: string;
  category: Category;
  pseudonym?: string;
};

export async function fetchMessages(
  recipient?: string,
): Promise<ReadonlyArray<Message>> {
  const q = recipient?.trim();
  const url = q
    ? `/api/messages?recipient=${encodeURIComponent(q)}`
    : "/api/messages";
  const res = await fetch(url);
  if (!res.ok) throw new Error(`list failed: ${res.status}`);
  const data = (await res.json()) as {
    items: Message[];
  };
  return data.items;
}
export async function fetchMessage(id: string): Promise<Message | null> {
  const res = await fetch(`/api/messages/${encodeURIComponent(id)}`);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`detail failed: ${res.status}`);
  return (await res.json()) as Message;
}
export async function submitMessage(input: SubmitInput): Promise<Message> {
  const res = await fetch("/api/messages", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!res.ok) throw new Error(`submit failed: ${res.status}`);
  return (await res.json()) as Message;
}

export type ReviewMessage = Message & {
  status: string;
};

export type ReviewResult =
  | {
    ok: "ready";
    msg: ReviewMessage;
  }
  | {
    ok: "unauthorized";
  }
  | {
    ok: "notfound";
  }
  | {
    ok: "error";
  };
export async function fetchReview(id: string): Promise<ReviewResult> {
  const res = await fetch(`/api/review/${encodeURIComponent(id)}`, {
    credentials: "include",
  });
  if (res.status === 401) return { ok: "unauthorized" };
  if (res.status === 404) return { ok: "notfound" };
  if (!res.ok) return { ok: "error" };
  return { ok: "ready", msg: (await res.json()) as ReviewMessage };
}
export type HistoryEntry = {
  messageId: string;
  recipient: string;
  fromStatus: string | null;
  toStatus: string;
  actor: string;
  createdAt: string;
};
export async function fetchHistory(): Promise<ReadonlyArray<HistoryEntry>> {
  const res = await fetch("/api/history");
  if (!res.ok) throw new Error(`history failed: ${res.status}`);
  const data = (await res.json()) as {
    entries: HistoryEntry[];
  };
  return data.entries;
}
export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
