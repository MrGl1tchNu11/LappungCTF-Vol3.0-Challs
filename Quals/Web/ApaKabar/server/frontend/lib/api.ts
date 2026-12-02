export type User = {
  id: number;
  username: string;
  displayName: string;

  isModerator?: boolean;
};

export type SearchResult = User & { isContact: boolean };

export type Message = {
  id: number;
  conversationId: number;
  senderId: number;
  senderName: string;
  body: string;
  createdAt: string;
  deleted: boolean;
};


export type Receipt = {
  deliveredId: number;
  readId: number;
};

export type Conversation = Receipt &
  (
    | { id: number; kind: "direct"; peer: User; lastMessage: Message | null }
    | { id: number; kind: "group"; name: string; lastMessage: Message | null }
  );

export type GroupRole = "owner" | "admin" | "member";

export type GroupMember = User & { role: GroupRole };

export type WorkflowAction = "announce" | "assign_runner";

export type Workflow = {
  id: number;
  name: string;
  action: WorkflowAction;
  message?: string;
};

export type Group = {
  id: number;
  name: string;
  adminsOnlySend: boolean;
  myRole: GroupRole;
  members: GroupMember[];
  workflows: Workflow[];
};

export type MessagePage = Receipt & {
  messages: Message[];
  hasMore: boolean;
};


export type RealtimeEvent =
  | { type: "message"; message: Message }
  | { type: "group"; conversationId: number }
  | { type: "delete"; conversationId: number; messageId: number }
  | ({ type: "receipt"; conversationId: number } & Receipt);

type ErrorBody = {
  error?: string;
  field?: string;
};

export class ApiError extends Error {
  readonly status: number;
  readonly field?: string;

  constructor(status: number, message: string, field?: string) {
    super(message);
    this.status = status;
    this.field = field;
  }
}

export function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : "Terjadi kesalahan.";
}


export async function api<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const hasBody = options.body !== undefined;
  let res: Response;
  try {
    res = await fetch(`/api/v1${path}`, {
      method: options.method ?? "GET",
      headers: hasBody ? { "Content-Type": "application/json" } : undefined,
      body: hasBody ? JSON.stringify(options.body) : undefined,
    });
  } catch {
    throw new ApiError(0, "Tidak dapat terhubung ke server.");
  }
  if (res.status === 204) {
    return undefined as T;
  }
  const data: unknown = await res.json().catch(() => null);
  if (!res.ok) {
    const body = (data ?? {}) as ErrorBody;
    throw new ApiError(res.status, body.error ?? "Terjadi kesalahan pada server.", body.field);
  }
  return data as T;
}
