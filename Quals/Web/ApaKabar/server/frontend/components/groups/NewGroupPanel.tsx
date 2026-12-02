"use client";

import { useState, type FormEvent } from "react";
import { ContactList, PersonCheckRow, RowList } from "@/components/chat/Rows";
import sidebar from "@/components/chat/sidebar.module.css";
import { Field } from "@/components/ui/Field";
import { Icon } from "@/components/ui/Icon";
import { useContacts } from "@/features/chat/useContacts";
import { api, ApiError, errorMessage, type Group } from "@/lib/api";
import styles from "./groups.module.css";


export function NewGroupPanel({ onBack, onCreated }: { onBack: () => void; onCreated: (group: Group) => void }) {
  const { contacts, retry } = useContacts();
  const [name, setName] = useState("");
  const [selected, setSelected] = useState<number[]>([]);
  const [error, setError] = useState<{ field?: string; message: string } | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    setSaving(true);
    setError(null);
    try {
      onCreated(await api<Group>("/groups", { method: "POST", body: { name, memberIds: selected } }));
    } catch (err) {
      setError({ field: err instanceof ApiError ? err.field : undefined, message: errorMessage(err) });
      setSaving(false);
    }
  }

  function toggle(id: number, checked: boolean) {
    setSelected((prev) => (checked ? [...prev, id] : prev.filter((x) => x !== id)));
  }

  return (
    <>
      <header className={sidebar.panelHead}>
        <button className={sidebar.iconButton} type="button" aria-label="Kembali" onClick={onBack}>
          <Icon name="arrow-left" />
        </button>
        <h1 className={sidebar.panelTitle}>Grup baru</h1>
      </header>
      <form className={styles.form} onSubmit={handleSubmit} noValidate>
        <div className={styles.nameField}>
          <Field
            label="Nama grup"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={40}
            autoComplete="off"
            autoFocus
            error={error?.field === "name" ? error.message : undefined}
          />
        </div>
        <h2 className={sidebar.sectionLabel}>
          Pilih anggota{selected.length > 0 && ` (${selected.length})`}
        </h2>
        <div className={sidebar.scroll}>
          <ContactList contacts={contacts} onRetry={retry} emptyText="Belum ada kontak. Tambahkan kontak lewat Obrolan baru.">
            {(people) => (
              <RowList label="Pilih anggota">
                {people.map((person) => (
                  <PersonCheckRow
                    key={person.id}
                    person={person}
                    checked={selected.includes(person.id)}
                    onChange={(checked) => toggle(person.id, checked)}
                  />
                ))}
              </RowList>
            )}
          </ContactList>
        </div>
        <div className={styles.foot}>
          {error && error.field !== "name" && (
            <p className={styles.error} role="alert">
              {error.message}
            </p>
          )}
          <button className={styles.primary} type="submit" disabled={saving || !name.trim() || selected.length === 0}>
            Buat grup
          </button>
        </div>
      </form>
    </>
  );
}
