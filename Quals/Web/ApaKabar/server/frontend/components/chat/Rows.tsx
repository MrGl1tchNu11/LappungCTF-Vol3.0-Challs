import type { ReactNode } from "react";
import { Avatar } from "@/components/ui/Avatar";
import type { Load } from "@/features/chat/useContacts";
import type { Conversation, User } from "@/lib/api";
import { formatListTime } from "@/lib/format";
import { Ticks } from "./Ticks";
import sidebar from "./sidebar.module.css";
import styles from "./Rows.module.css";

export function ConversationRow({
  conversation,
  me,
  selected,
  onOpen,
}: {
  conversation: Conversation;
  me: User;
  selected: boolean;
  onOpen: () => void;
}) {
  const last = conversation.lastMessage;
  const mine = last?.senderId === me.id;
  const isGroup = conversation.kind === "group";
  let preview = "Belum ada pesan";
  if (last?.deleted) {
    preview = mine ? "Anda menghapus pesan ini" : "Pesan ini dihapus";
  } else if (last) {
    if (mine) preview = `Anda: ${last.body}`;
    else preview = isGroup ? `${last.senderName}: ${last.body}` : last.body;
  }
  return (
    <li>
      <button className={styles.row} type="button" aria-current={selected ? "true" : undefined} onClick={onOpen}>
        <Avatar size="md" group={isGroup} />
        <span className={styles.main}>
          <span className={styles.name}>{isGroup ? conversation.name : conversation.peer.displayName}</span>
          <span className={`${styles.secondary} ${styles.preview}`}>
            {last && mine && !last.deleted && <Ticks messageId={last.id} receipt={conversation} />}
            <span className={styles.previewText}>{preview}</span>
          </span>
        </span>
        {last && (
          <time className={styles.meta} dateTime={last.createdAt}>
            {formatListTime(last.createdAt)}
          </time>
        )}
      </button>
    </li>
  );
}


export function PersonRow({ person, onOpen, action }: { person: User; onOpen?: () => void; action?: ReactNode }) {
  const content = (
    <>
      <Avatar size="md" />
      <span className={styles.main}>
        <span className={styles.name}>{person.displayName}</span>
        <span className={styles.secondary}>@{person.username}</span>
      </span>
    </>
  );
  return (
    <li className={styles.person}>
      {onOpen ? (
        <button className={styles.row} type="button" onClick={onOpen}>
          {content}
        </button>
      ) : (
        <div className={styles.row}>{content}</div>
      )}
      {action && <span className={styles.action}>{action}</span>}
    </li>
  );
}


export function PersonCheckRow({
  person,
  checked,
  onChange,
}: {
  person: User;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <li>
      <label className={`${styles.row} ${styles.checkRow}`}>
        <Avatar size="md" />
        <span className={styles.main}>
          <span className={styles.name}>{person.displayName}</span>
          <span className={styles.secondary}>@{person.username}</span>
        </span>
        <input className={styles.check} type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      </label>
    </li>
  );
}


export function ContactList({
  contacts,
  onRetry,
  emptyText,
  children,
}: {
  contacts: Load<User[]>;
  onRetry: () => void;
  emptyText: string;
  children: (people: User[]) => ReactNode;
}) {
  if (contacts.status === "loading") return <p className={sidebar.stateText}>Memuat kontak…</p>;
  if (contacts.status === "error") {
    return (
      <div className={sidebar.stateError}>
        <p>{contacts.message}</p>
        <button className={sidebar.retry} type="button" onClick={onRetry}>
          Coba lagi
        </button>
      </div>
    );
  }
  if (contacts.data.length === 0) return <p className={sidebar.stateText}>{emptyText}</p>;
  return children(contacts.data);
}

export function SkeletonRows() {
  return (
    <ul className={styles.list} aria-hidden="true">
      {Array.from({ length: 6 }, (_, i) => (
        <li key={i} className={styles.row}>
          <span className={styles.skeletonAvatar} />
          <span className={styles.main}>
            <span className={`${styles.skeleton} ${styles.skeletonWide}`} />
            <span className={`${styles.skeleton} ${styles.skeletonNarrow}`} />
          </span>
        </li>
      ))}
    </ul>
  );
}

export function RowList({ label, children }: { label: string; children: ReactNode }) {
  return (
    <ul className={styles.list} aria-label={label}>
      {children}
    </ul>
  );
}
