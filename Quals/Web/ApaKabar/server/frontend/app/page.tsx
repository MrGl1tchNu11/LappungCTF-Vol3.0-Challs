"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ChatPane } from "@/components/chat/ChatPane";
import { NewChatPanel } from "@/components/chat/NewChatPanel";
import { ConversationRow, RowList, SkeletonRows } from "@/components/chat/Rows";
import sidebar from "@/components/chat/sidebar.module.css";
import { GroupInfo } from "@/components/groups/GroupInfo";
import { NewGroupPanel } from "@/components/groups/NewGroupPanel";
import { Avatar } from "@/components/ui/Avatar";
import { Icon } from "@/components/ui/Icon";
import { useChats } from "@/features/chat/useChats";
import { api, ApiError, type Conversation, type Group, type User } from "@/lib/api";
import styles from "./page.module.css";

type Session =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; user: User };

type View = "chats" | "newChat" | "newGroup" | "settings";

export default function Home() {
  const router = useRouter();
  const [session, setSession] = useState<Session>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    api<User>("/me").then(
      (user) => {
        if (active) setSession({ status: "ready", user });
      },
      (err: unknown) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/login");
          return;
        }
        setSession({ status: "error", message: err instanceof Error ? err.message : "Terjadi kesalahan." });
      },
    );
    return () => {
      active = false;
    };
  }, [router, attempt]);

  if (session.status === "loading") {
    return <p className={styles.fullState}>Memuat…</p>;
  }
  if (session.status === "error") {
    return (
      <div className={`${styles.fullState} ${styles.errorState}`}>
        <p>{session.message}</p>
        <button
          className={sidebar.retry}
          type="button"
          onClick={() => {
            setSession({ status: "loading" });
            setAttempt((n) => n + 1);
          }}
        >
          Coba lagi
        </button>
      </div>
    );
  }
  return <Shell me={session.user} />;
}

function Shell({ me }: { me: User }) {
  const router = useRouter();
  const chats = useChats();
  const [view, setView] = useState<View>("chats");
  const [filter, setFilter] = useState("");
  const [infoOpen, setInfoOpen] = useState(false);
  const [logoutError, setLogoutError] = useState("");

  async function logout() {
    setLogoutError("");
    try {
      await api<void>("/auth/logout", { method: "POST" });
      router.replace("/login");
    } catch (err) {
      setLogoutError(err instanceof Error ? err.message : "Gagal keluar.");
    }
  }

  function openChat(peer: User) {
    chats.openChat(peer);
    setInfoOpen(false);
    setView("chats");
  }

  function openConversation(c: Conversation) {
    if (c.kind === "direct") {
      openChat(c.peer);
      return;
    }
    chats.openGroup(c.id, c.name);
    setInfoOpen(false);
  }

  function groupCreated(g: Group) {
    chats.showCreatedGroup(g);
    setInfoOpen(false);
    setView("chats");
  }

  const needle = filter.trim().toLowerCase();
  const conversations =
    chats.list.status === "ready"
      ? chats.list.conversations.filter((c) => {
          if (!needle) return true;
          if (c.kind === "group") return c.name.toLowerCase().includes(needle);
          return c.peer.displayName.toLowerCase().includes(needle) || c.peer.username.includes(needle);
        })
      : [];

  const target = chats.target;
  const group = chats.group.status === "ready" ? chats.group.group : null;
  let chatPane = null;
  if (target?.kind === "direct") {
    chatPane = (
      <ChatPane
        key={`direct-${target.peer.id}`}
        me={me}
        title={target.peer.displayName}
        subtitle={`@${target.peer.username}`}
        isGroup={false}
        thread={chats.thread}
        onSend={chats.send}
        onDelete={chats.deleteMessage}
        onRead={chats.markRead}
        onLoadOlder={chats.loadOlder}
        onRetry={chats.retryThread}
        onBack={chats.closeChat}
      />
    );
  } else if (target?.kind === "group" && infoOpen && group) {
    chatPane = (
      <GroupInfo
        me={me}
        group={group}
        onBack={() => setInfoOpen(false)}
        onChanged={chats.applyGroup}
        onLeft={chats.leftGroup}
      />
    );
  } else if (target?.kind === "group") {
    let subtitle = "Memuat anggota…";
    if (chats.group.status === "error") subtitle = "Gagal memuat anggota. Ketuk untuk coba lagi.";
    if (group) subtitle = group.members.map((m) => (m.id === me.id ? "Anda" : m.displayName)).join(", ");
    chatPane = (
      <ChatPane
        key={`group-${target.conversationId}`}
        me={me}
        title={group?.name ?? target.name}
        subtitle={subtitle}
        isGroup
        sendBlocked={
          group?.adminsOnlySend && group.myRole === "member" ? "Hanya admin yang dapat mengirim pesan ke grup ini" : undefined
        }
        thread={chats.thread}
        onSend={chats.send}
        onDelete={chats.deleteMessage}
        onRead={chats.markRead}
        onLoadOlder={chats.loadOlder}
        onRetry={chats.retryThread}
        onBack={chats.closeChat}
        onOpenInfo={() => (chats.group.status === "error" ? chats.retryGroup() : setInfoOpen(true))}
      />
    );
  }

  return (
    <div className={styles.app} data-view={target ? "chat" : "list"}>
      <nav className={styles.rail} aria-label="Navigasi utama">
        <button
          className={styles.railButton}
          type="button"
          aria-label="Chat"
          aria-current={view !== "settings" ? "page" : undefined}
          onClick={() => setView("chats")}
        >
          <Icon name="chat" />
        </button>
        <span className={styles.railSpacer} />
        <button
          className={styles.railButton}
          type="button"
          aria-label="Pengaturan dan profil"
          aria-current={view === "settings" ? "page" : undefined}
          onClick={() => setView("settings")}
        >
          <Avatar size="xs" />
        </button>
      </nav>

      <aside className={styles.sidebar} aria-label={view === "settings" ? "Pengaturan" : "Daftar obrolan"}>
        {view === "newChat" && (
          <NewChatPanel onBack={() => setView("chats")} onOpen={openChat} onNewGroup={() => setView("newGroup")} />
        )}
        {view === "newGroup" && <NewGroupPanel onBack={() => setView("newChat")} onCreated={groupCreated} />}

        {view === "settings" && (
          <>
            <header className={sidebar.head}>
              <h1 className={sidebar.brand}>{me.displayName}</h1>
            </header>
            <p className={styles.username}>@{me.username}</p>
            {me.isModerator && <p className={styles.modBadge}>Moderator</p>}
            <ul className={styles.settings}>
              <li>
                <button className={`${styles.setting} ${styles.danger}`} type="button" onClick={logout}>
                  <Icon name="logout" />
                  Keluar
                </button>
              </li>
            </ul>
            {logoutError && (
              <p className={styles.settingsError} role="alert">
                {logoutError}
              </p>
            )}
          </>
        )}

        {view === "chats" && (
          <>
            <header className={sidebar.head}>
              <h1 className={sidebar.brand}>ApaaKabaar</h1>
              <button className={sidebar.fab} type="button" aria-label="Obrolan baru" onClick={() => setView("newChat")}>
                <Icon name="chat-plus" />
              </button>
            </header>
            <label className={sidebar.search}>
              <Icon name="search" />
              <span className={sidebar.srOnly}>Cari obrolan</span>
              <input
                type="search"
                placeholder="Cari atau mulai obrolan baru"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              />
            </label>
            <div className={sidebar.scroll}>
              {chats.list.status === "loading" && <SkeletonRows />}
              {chats.list.status === "error" && (
                <div className={sidebar.stateError}>
                  <p>{chats.list.message}</p>
                  <button className={sidebar.retry} type="button" onClick={chats.retryList}>
                    Coba lagi
                  </button>
                </div>
              )}
              {chats.list.status === "ready" && conversations.length === 0 && (
                <p className={sidebar.stateText}>{needle ? "Tidak ada obrolan yang cocok" : "Belum ada obrolan"}</p>
              )}
              {conversations.length > 0 && (
                <RowList label="Obrolan">
                  {conversations.map((c) => (
                    <ConversationRow
                      key={c.id}
                      conversation={c}
                      me={me}
                      selected={target?.conversationId === c.id}
                      onOpen={() => openConversation(c)}
                    />
                  ))}
                </RowList>
              )}
            </div>
          </>
        )}
      </aside>

      <main className={styles.main}>
        {chatPane ?? (
          <div className={styles.emptyPane}>
            <section className={styles.welcome} aria-labelledby="welcome-title">
              <span className={styles.welcomeIcon}>
                <Icon name="chat" />
              </span>
              <h2 id="welcome-title">Selamat datang di ApaaKabaar</h2>
              <p>Pilih obrolan di sebelah kiri atau mulai percakapan baru dengan kontak Anda.</p>
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
