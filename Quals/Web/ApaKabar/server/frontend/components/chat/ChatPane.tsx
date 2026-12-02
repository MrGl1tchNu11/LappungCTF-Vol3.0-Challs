"use client";

import { Fragment, useEffect, useLayoutEffect, useRef, useState, type FormEvent } from "react";
import { Avatar } from "@/components/ui/Avatar";
import { Icon } from "@/components/ui/Icon";
import type { Message, User } from "@/lib/api";
import { formatDay, formatTime, isSameDay } from "@/lib/format";
import type { Thread } from "@/features/chat/useChats";
import { Ticks } from "./Ticks";
import styles from "./ChatPane.module.css";

type ChatPaneProps = {
  me: User;
  title: string;
  subtitle: string;
  isGroup: boolean;

  sendBlocked?: string;
  thread: Thread;
  onSend: (body: string) => Promise<void>;
  onDelete: (messageId: number) => Promise<void>;

  onRead: (msg: Message) => void;
  onLoadOlder: () => void;
  onRetry: () => void;
  onBack: () => void;
  onOpenInfo?: () => void;
};


export function ChatPane({
  me,
  title,
  subtitle,
  isGroup,
  sendBlocked,
  thread,
  onSend,
  onDelete,
  onRead,
  onLoadOlder,
  onRetry,
  onBack,
  onOpenInfo,
}: ChatPaneProps) {
  const messagesRef = useRef<HTMLDivElement>(null);
  const [pendingDelete, setPendingDelete] = useState<number | null>(null);
  const [deleteError, setDeleteError] = useState("");
  const deleteRef = useRef<HTMLDialogElement>(null);
  const lastId = thread.status === "ready" ? thread.messages.at(-1)?.id : undefined;
  const lastIncoming = thread.status === "ready" ? thread.messages.findLast((m) => m.senderId !== me.id) : undefined;
  const reportedId = useRef(0);

  useLayoutEffect(() => {
    const el = messagesRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [lastId]);


  useEffect(() => {
    if (!lastIncoming) return;
    const report = () => {
      if (document.visibilityState !== "visible" || lastIncoming.id <= reportedId.current) return;
      reportedId.current = lastIncoming.id;
      onRead(lastIncoming);
    };
    report();
    document.addEventListener("visibilitychange", report);
    return () => document.removeEventListener("visibilitychange", report);
  }, [lastIncoming, onRead]);

  useEffect(() => {
    const el = deleteRef.current;
    if (!el) return;
    if (pendingDelete !== null && !el.open) el.showModal();
    if (pendingDelete === null && el.open) el.close();
  }, [pendingDelete]);

  async function confirmDelete() {
    if (pendingDelete === null) return;
    setDeleteError("");
    try {
      await onDelete(pendingDelete);
      setPendingDelete(null);
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : "Gagal menghapus pesan.");
    }
  }


  const TitleTag = onOpenInfo ? "span" : "h2";
  const heading = (
    <>
      <Avatar size="sm" group={isGroup} />
      <span className={styles.title}>
        <TitleTag className={styles.titleMain}>{title}</TitleTag>
        <span className={styles.titleSub}>{subtitle}</span>
      </span>
    </>
  );

  return (
    <section className={styles.chat} aria-label={isGroup ? `Grup ${title}` : `Obrolan dengan ${title}`}>
      <header className={styles.head}>
        <button className={styles.back} type="button" aria-label="Kembali ke daftar obrolan" onClick={onBack}>
          <Icon name="arrow-left" />
        </button>
        {onOpenInfo ? (
          <button className={styles.titleButton} type="button" aria-label={`Info grup ${title}`} onClick={onOpenInfo}>
            {heading}
          </button>
        ) : (
          heading
        )}
      </header>

      <div ref={messagesRef} className={styles.messages} role="log" aria-live="polite">
        {thread.status === "loading" && <p className={styles.state}>Memuat pesan…</p>}
        {thread.status === "error" && (
          <div className={styles.state}>
            <p className={styles.error}>{thread.message}</p>
            <button className={styles.outlineButton} type="button" onClick={onRetry}>
              Coba lagi
            </button>
          </div>
        )}
        {thread.status === "ready" && thread.messages.length === 0 && (
          <p className={styles.state}>Belum ada pesan. Kirim pesan pertama.</p>
        )}
        {thread.status === "ready" && thread.hasMore && (
          <button
            className={`${styles.outlineButton} ${styles.older}`}
            type="button"
            onClick={onLoadOlder}
            disabled={thread.older === "loading"}
          >
            {thread.older === "failed" ? "Gagal memuat. Coba lagi" : "Muat pesan sebelumnya"}
          </button>
        )}
        {thread.status === "ready" &&
          thread.messages.map((m, i) => {
            const prev = thread.messages[i - 1];
            const newDay = !prev || !isSameDay(prev.createdAt, m.createdAt);
            const startsGroup = newDay || prev.senderId !== m.senderId;
            const mine = m.senderId === me.id;
            const showSender = isGroup && !mine && startsGroup;
            const classes = [styles.msg, mine ? styles.out : styles.in, startsGroup && styles.tail];
            return (
              <Fragment key={m.id}>
                {newDay && <p className={styles.datePill}>{formatDay(m.createdAt)}</p>}
                <div className={classes.filter(Boolean).join(" ")}>
                  {m.deleted ? (
                    <span className={styles.deleted}>
                      <Icon name="ban" />
                      {mine ? "Anda menghapus pesan ini" : "Pesan ini dihapus"}
                    </span>
                  ) : (
                    <>
                      {showSender ? (
                        <span className={`${styles.sender} ${styles[`sender${(m.senderId % 5) + 1}`]}`}>{m.senderName}</span>
                      ) : (
                        <span className={styles.srOnly}>{mine ? "Anda:" : `${m.senderName}:`}</span>
                      )}
                      <span className={styles.text}>{m.body}</span>
                      <span className={styles.meta}>
                        <time dateTime={m.createdAt}>{formatTime(m.createdAt)}</time>
                        {mine && <Ticks messageId={m.id} receipt={thread} />}
                      </span>
                      {mine && (
                        <button
                          className={styles.del}
                          type="button"
                          aria-label="Hapus pesan"
                          onClick={() => setPendingDelete(m.id)}
                        >
                          <Icon name="trash" />
                        </button>
                      )}
                    </>
                  )}
                </div>
              </Fragment>
            );
          })}
      </div>

      {sendBlocked ? <p className={styles.blocked}>{sendBlocked}</p> : <Composer onSend={onSend} />}

      <dialog ref={deleteRef} className={styles.dialog} aria-labelledby="delete-title" onClose={() => setPendingDelete(null)}>
        <h2 id="delete-title">Hapus pesan?</h2>
        <p>Pesan ini akan dihapus untuk semua orang di obrolan.</p>
        {deleteError && (
          <p className={styles.error} role="alert">
            {deleteError}
          </p>
        )}
        <div className={styles.dialogActions}>
          <button className={styles.outlineButton} type="button" onClick={() => setPendingDelete(null)}>
            Batal
          </button>
          <button className={styles.dangerButton} type="button" onClick={confirmDelete}>
            Hapus
          </button>
        </div>
      </dialog>
    </section>
  );
}

function Composer({ onSend }: { onSend: (body: string) => Promise<void> }) {
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = text.trim();
    if (!body || sending) return;
    setSending(true);
    setError("");
    try {
      await onSend(body);
      setText("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Pesan gagal dikirim.");
    } finally {
      setSending(false);
    }
  }

  return (
    <form className={styles.composer} onSubmit={handleSubmit}>
      {error && (
        <p className={styles.sendError} role="alert">
          {error}
        </p>
      )}
      <div className={styles.bar}>
        <input
          className={styles.input}
          aria-label="Pesan"
          placeholder="Ketik pesan"
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={2000}
          autoComplete="off"
          autoFocus
        />
        <button className={styles.send} type="submit" aria-label="Kirim" disabled={!text.trim() || sending}>
          <Icon name="send" />
        </button>
      </div>
    </form>
  );
}
