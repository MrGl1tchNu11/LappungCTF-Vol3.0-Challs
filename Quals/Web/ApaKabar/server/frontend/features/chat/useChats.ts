"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  api,
  ApiError,
  errorMessage,
  type Conversation,
  type Group,
  type Message,
  type MessagePage,
  type RealtimeEvent,
  type Receipt,
  type User,
} from "@/lib/api";


export type ChatTarget =
  | { kind: "direct"; peer: User; conversationId: number | null }
  | { kind: "group"; conversationId: number; name: string };

export type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; conversations: Conversation[] };

export type Thread =
  | { status: "loading" }
  | { status: "error"; message: string }
  | ({ status: "ready"; older: "idle" | "loading" | "failed" } & MessagePage);


export type GroupState = { status: "loading" } | { status: "error"; message: string } | { status: "ready"; group: Group };

const emptyThread: Thread = { status: "ready", messages: [], hasMore: false, older: "idle", deliveredId: 0, readId: 0 };

function upsertFirst(conversations: Conversation[], conv: Conversation): Conversation[] {
  return [conv, ...conversations.filter((c) => c.id !== conv.id)];
}


function latest(a: Receipt, b: Receipt): Receipt {
  return { deliveredId: Math.max(a.deliveredId, b.deliveredId), readId: Math.max(a.readId, b.readId) };
}

export function useChats() {
  const [list, setList] = useState<ListState>({ status: "loading" });
  const [target, setTarget] = useState<ChatTarget | null>(null);
  const [thread, setThread] = useState<Thread>({ status: "loading" });
  const [group, setGroup] = useState<GroupState>({ status: "loading" });

  const activeId = useRef<number | null>(null);
  const known = useRef<Conversation[]>([]);

  useEffect(() => {
    known.current = list.status === "ready" ? list.conversations : [];
  }, [list]);

  const loadList = useCallback(() => {
    api<Conversation[]>("/conversations").then(
      (conversations) => setList({ status: "ready", conversations }),
      (err: unknown) => setList({ status: "error", message: errorMessage(err) }),
    );
  }, []);

  const loadThread = useCallback((id: number) => {
    setThread({ status: "loading" });
    api<MessagePage>(`/conversations/${id}/messages`).then(
      (page) => {
        if (activeId.current === id) setThread({ status: "ready", ...page, older: "idle" });
      },
      (err: unknown) => {
        if (activeId.current === id) setThread({ status: "error", message: errorMessage(err) });
      },
    );
  }, []);

  const loadGroup = useCallback((id: number) => {
    api<Group>(`/groups/${id}`).then(
      (g) => {
        if (activeId.current === id) setGroup({ status: "ready", group: g });
      },
      (err: unknown) => {
        if (activeId.current !== id) return;

        if (err instanceof ApiError && err.status === 404) {
          activeId.current = null;
          setTarget(null);
          return;
        }
        setGroup({ status: "error", message: errorMessage(err) });
      },
    );
  }, []);

  const showMessage = useCallback((msg: Message) => {
    if (activeId.current === msg.conversationId) {
      setThread((prev) =>
        prev.status === "ready" && !prev.messages.some((m) => m.id === msg.id)
          ? { ...prev, messages: [...prev.messages, msg] }
          : prev,
      );
    }
    setList((prev) => {
      if (prev.status !== "ready") return prev;
      const conv = prev.conversations.find((c) => c.id === msg.conversationId);
      if (!conv || (conv.lastMessage && conv.lastMessage.id >= msg.id)) return prev;
      return { ...prev, conversations: upsertFirst(prev.conversations, { ...conv, lastMessage: msg }) };
    });
  }, []);

  const showReceipt = useCallback((id: number, receipt: Receipt) => {
    if (activeId.current === id) {
      setThread((prev) => (prev.status === "ready" ? { ...prev, ...latest(prev, receipt) } : prev));
    }
    setList((prev) =>
      prev.status === "ready"
        ? { ...prev, conversations: prev.conversations.map((c) => (c.id === id ? { ...c, ...latest(c, receipt) } : c)) }
        : prev,
    );
  }, []);

  const markDeleted = useCallback((convID: number, messageId: number) => {
    if (activeId.current === convID) {
      setThread((prev) =>
        prev.status === "ready"
          ? { ...prev, messages: prev.messages.map((m) => (m.id === messageId ? { ...m, deleted: true, body: "" } : m)) }
          : prev,
      );
    }
    setList((prev) =>
      prev.status === "ready"
        ? {
            ...prev,
            conversations: prev.conversations.map((c) =>
              c.lastMessage?.id === messageId ? { ...c, lastMessage: { ...c.lastMessage, deleted: true, body: "" } } : c,
            ),
          }
        : prev,
    );
  }, []);

  const handleEvent = useCallback(
    (event: RealtimeEvent) => {
      if (event.type === "group") {
        loadList();
        if (activeId.current === event.conversationId) loadGroup(event.conversationId);
        return;
      }
      if (event.type === "receipt") {
        showReceipt(event.conversationId, event);
        return;
      }
      if (event.type === "delete") {
        markDeleted(event.conversationId, event.messageId);
        return;
      }

      if (!known.current.some((c) => c.id === event.message.conversationId)) loadList();
      showMessage(event.message);
    },
    [loadList, loadGroup, showMessage, showReceipt, markDeleted],
  );

  useEffect(() => {
    loadList();
  }, [loadList]);


  const targetKind = useRef<ChatTarget["kind"] | null>(null);
  useEffect(() => {
    targetKind.current = target?.kind ?? null;
  }, [target]);

  useEffect(() => {
    let socket: WebSocket | null = null;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let failures = 0;
    let stopped = false;

    const connect = () => {
      const scheme = location.protocol === "https:" ? "wss" : "ws";
      socket = new WebSocket(`${scheme}://${location.host}/api/v1/ws`);
      socket.onopen = () => {

        if (failures > 0) {
          loadList();
          if (activeId.current !== null) {
            loadThread(activeId.current);
            if (targetKind.current === "group") loadGroup(activeId.current);
          }
        }
        failures = 0;
      };
      socket.onmessage = (e: MessageEvent<string>) => handleEvent(JSON.parse(e.data) as RealtimeEvent);
      socket.onclose = () => {
        if (stopped) return;
        failures += 1;
        retry = setTimeout(connect, Math.min(1000 * 2 ** failures, 15_000));
      };
    };

    connect();
    return () => {
      stopped = true;
      clearTimeout(retry);
      socket?.close();
    };
  }, [handleEvent, loadList, loadThread, loadGroup]);

  function openChat(peer: User) {
    const existing = known.current.find((c) => c.kind === "direct" && c.peer.id === peer.id);
    const id = existing?.id ?? null;
    activeId.current = id;
    setTarget({ kind: "direct", peer, conversationId: id });
    if (id === null) {
      setThread(emptyThread);
    } else {
      loadThread(id);
    }
  }

  function openGroup(id: number, name: string) {
    activeId.current = id;
    setTarget({ kind: "group", conversationId: id, name });
    setGroup({ status: "loading" });
    loadThread(id);
    loadGroup(id);
  }

  function closeChat() {
    activeId.current = null;
    setTarget(null);
  }


  function showCreatedGroup(g: Group) {
    activeId.current = g.id;
    setTarget({ kind: "group", conversationId: g.id, name: g.name });
    setThread(emptyThread);
    setGroup({ status: "ready", group: g });
    loadList();
  }


  function applyGroup(g: Group) {
    if (activeId.current === g.id) setGroup({ status: "ready", group: g });
    loadList();
  }

  function leftGroup() {
    closeChat();
    loadList();
  }


  async function send(body: string) {
    if (!target) return;
    let id = target.conversationId;
    if (id === null && target.kind === "direct") {
      const conv = await api<Conversation>("/conversations/direct", {
        method: "POST",
        body: { userId: target.peer.id },
      });
      id = conv.id;
      activeId.current = id;
      setTarget({ ...target, conversationId: id });
      setList((prev) => (prev.status === "ready" ? { ...prev, conversations: upsertFirst(prev.conversations, conv) } : prev));
    }
    const msg = await api<Message>(`/conversations/${id}/messages`, { method: "POST", body: { body } });
    showMessage(msg);
  }


  async function deleteMessage(messageId: number) {
    const id = target?.conversationId;
    if (id == null) return;
    await api<Message>(`/conversations/${id}/messages/${messageId}`, { method: "DELETE" });
    markDeleted(id, messageId);
  }


  const markRead = useCallback((msg: Message) => {
    api<void>(`/conversations/${msg.conversationId}/read`, { method: "POST", body: { messageId: msg.id } }).catch(
      () => undefined,
    );
  }, []);

  function loadOlder() {
    const id = target?.conversationId;
    if (id == null || thread.status !== "ready" || !thread.hasMore || thread.older === "loading") return;
    const before = thread.messages[0].id;
    setThread({ ...thread, older: "loading" });
    api<MessagePage>(`/conversations/${id}/messages?before=${before}`).then(
      (page) => {
        if (activeId.current !== id) return;
        setThread((prev) =>
          prev.status === "ready"
            ? {
                ...prev,
                ...latest(prev, page),
                messages: [...page.messages, ...prev.messages],
                hasMore: page.hasMore,
                older: "idle",
              }
            : prev,
        );
      },
      () => {
        if (activeId.current !== id) return;
        setThread((prev) => (prev.status === "ready" ? { ...prev, older: "failed" } : prev));
      },
    );
  }

  function retryList() {
    setList({ status: "loading" });
    loadList();
  }

  function retryThread() {
    if (target?.conversationId != null) loadThread(target.conversationId);
  }

  function retryGroup() {
    if (target?.kind !== "group") return;
    setGroup({ status: "loading" });
    loadGroup(target.conversationId);
  }

  return {
    list,
    target,
    thread,
    group,
    openChat,
    openGroup,
    closeChat,
    showCreatedGroup,
    applyGroup,
    leftGroup,
    send,
    deleteMessage,
    markRead,
    loadOlder,
    retryList,
    retryThread,
    retryGroup,
  };
}
