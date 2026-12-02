"use client";

import { useEffect, useState, type ChangeEvent } from "react";
import { Avatar } from "@/components/ui/Avatar";
import { Icon } from "@/components/ui/Icon";
import { useContacts, type Load } from "@/features/chat/useContacts";
import { api, errorMessage, type SearchResult, type User } from "@/lib/api";
import { ContactList, PersonRow, RowList } from "./Rows";
import rows from "./Rows.module.css";
import sidebar from "./sidebar.module.css";
import styles from "./NewChatPanel.module.css";


export function NewChatPanel({
  onBack,
  onOpen,
  onNewGroup,
}: {
  onBack: () => void;
  onOpen: (peer: User) => void;
  onNewGroup: () => void;
}) {
  const { contacts, retry, addLocal } = useContacts();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Load<SearchResult[]> | null>(null);
  const [addError, setAddError] = useState("");

  useEffect(() => {
    const q = query.trim();
    if (!q) return;
    let active = true;
    const timer = setTimeout(() => {
      api<SearchResult[]>(`/users?q=${encodeURIComponent(q)}`).then(
        (data) => active && setResults({ status: "ready", data }),
        (err: unknown) => active && setResults({ status: "error", message: errorMessage(err) }),
      );
    }, 300);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query]);

  function handleQuery(event: ChangeEvent<HTMLInputElement>) {
    setQuery(event.target.value);
    setResults(event.target.value.trim() ? { status: "loading" } : null);
    setAddError("");
  }

  async function addContact(person: SearchResult) {
    setAddError("");
    try {
      const added = await api<User>("/contacts", { method: "POST", body: { userId: person.id } });
      setResults((prev) =>
        prev?.status === "ready"
          ? { ...prev, data: prev.data.map((r) => (r.id === added.id ? { ...r, isContact: true } : r)) }
          : prev,
      );
      addLocal(added);
    } catch (err) {
      setAddError(errorMessage(err));
    }
  }

  return (
    <>
      <header className={sidebar.panelHead}>
        <button className={sidebar.iconButton} type="button" aria-label="Kembali" onClick={onBack}>
          <Icon name="arrow-left" />
        </button>
        <h1 className={sidebar.panelTitle}>Obrolan baru</h1>
      </header>
      <label className={sidebar.search}>
        <Icon name="search" />
        <span className={sidebar.srOnly}>Cari pengguna</span>
        <input type="search" placeholder="Cari nama atau nama pengguna" value={query} onChange={handleQuery} autoFocus />
      </label>
      {addError && (
        <p className={styles.addError} role="alert">
          {addError}
        </p>
      )}
      <div className={sidebar.scroll}>
        {results ? (
          <>
            <h2 className={sidebar.sectionLabel}>Hasil pencarian</h2>
            {results.status === "loading" && <p className={sidebar.stateText}>Mencari…</p>}
            {results.status === "error" && (
              <div className={sidebar.stateError}>
                <p>{results.message}</p>
              </div>
            )}
            {results.status === "ready" &&
              (results.data.length === 0 ? (
                <p className={sidebar.stateText}>Tidak ada pengguna yang cocok</p>
              ) : (
                <RowList label="Hasil pencarian">
                  {results.data.map((person) =>
                    person.isContact ? (
                      <PersonRow key={person.id} person={person} onOpen={() => onOpen(person)} />
                    ) : (
                      <PersonRow
                        key={person.id}
                        person={person}
                        action={
                          <button
                            className={rows.actionButton}
                            type="button"
                            aria-label={`Tambah ${person.displayName} ke kontak`}
                            onClick={() => addContact(person)}
                          >
                            <Icon name="user-plus" />
                            Tambah
                          </button>
                        }
                      />
                    ),
                  )}
                </RowList>
              ))}
          </>
        ) : (
          <>
            <RowList label="Tindakan">
              <li>
                <button className={rows.row} type="button" onClick={onNewGroup}>
                  <Avatar size="md" group />
                  <span className={rows.main}>
                    <span className={rows.name}>Grup baru</span>
                  </span>
                </button>
              </li>
            </RowList>
            <h2 className={sidebar.sectionLabel}>Kontak</h2>
            <ContactList contacts={contacts} onRetry={retry} emptyText="Belum ada kontak. Cari pengguna untuk menambahkannya.">
              {(people) => (
                <RowList label="Kontak">
                  {people.map((person) => (
                    <PersonRow key={person.id} person={person} onOpen={() => onOpen(person)} />
                  ))}
                </RowList>
              )}
            </ContactList>
          </>
        )}
      </div>
    </>
  );
}
