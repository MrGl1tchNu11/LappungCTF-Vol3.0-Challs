"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { ContactList, PersonRow, RowList } from "@/components/chat/Rows";
import rows from "@/components/chat/Rows.module.css";
import sidebar from "@/components/chat/sidebar.module.css";
import { Avatar } from "@/components/ui/Avatar";
import { Field } from "@/components/ui/Field";
import { Icon } from "@/components/ui/Icon";
import { useContacts } from "@/features/chat/useContacts";
import { api, errorMessage, type Group, type GroupMember, type GroupRole, type User, type WorkflowAction } from "@/lib/api";
import styles from "./groups.module.css";

const roleLabels: Record<GroupRole, string> = { owner: "Pemilik grup", admin: "Admin grup", member: "Anggota" };
const actionLabels: Record<WorkflowAction, string> = {
  announce: "Kirim pesan pengumuman",
  assign_runner: "Tetapkan pelaksana sebagai pengurus",
};

type Change = { label: string; path: string; method: "PATCH" | "DELETE"; body?: unknown; danger?: boolean };


function changesFor(myRole: GroupRole, target: GroupMember): Change[] {
  if (myRole === "member" || target.role === "owner") return [];
  const path = `/members/${target.id}`;
  const changes: Change[] = [];
  if (target.role === "member") changes.push({ label: "Jadikan admin grup", path, method: "PATCH", body: { role: "admin" } });
  if (target.role === "admin" && myRole === "owner") {
    changes.push({ label: "Berhentikan sebagai admin", path, method: "PATCH", body: { role: "member" } });
  }
  if (target.role === "member" || myRole === "owner") {
    changes.push({ label: "Keluarkan dari grup", path, method: "DELETE", danger: true });
  }
  return changes;
}

type Dialog = { kind: "member"; member: GroupMember; changes: Change[] } | { kind: "leave" };

export function GroupInfo({
  me,
  group,
  onBack,
  onChanged,
  onLeft,
}: {
  me: User;
  group: Group;
  onBack: () => void;
  onChanged: (group: Group) => void;
  onLeft: () => void;
}) {
  const canManage = group.myRole !== "member";
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [adding, setAdding] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const el = dialogRef.current;
    if (!el) return;
    if (dialog && !el.open) el.showModal();
    if (!dialog && el.open) el.close();
  }, [dialog]);

  async function change(path: string, method: string, body?: unknown) {
    setBusy(true);
    setError("");
    try {
      onChanged(await api<Group>(`/groups/${group.id}${path}`, { method, body }));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
      setDialog(null);
    }
  }

  async function leave() {
    setBusy(true);
    setError("");
    try {
      await api<void>(`/groups/${group.id}/leave`, { method: "POST" });
      onLeft();
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
      setDialog(null);
    }
  }




  async function createWorkflow(body: { name: string; action: WorkflowAction; message?: string }) {
    setBusy(true);
    setError("");
    try {
      const created = await api<Group["workflows"][number]>(`/groups/${group.id}/workflows`, { method: "POST", body });
      onChanged({ ...group, workflows: [...group.workflows, created] });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function deleteWorkflow(id: number) {
    setBusy(true);
    setError("");
    try {
      await api<void>(`/groups/${group.id}/workflows/${id}`, { method: "DELETE" });
      onChanged({ ...group, workflows: group.workflows.filter((w) => w.id !== id) });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={styles.info} aria-label={`Info grup ${group.name}`}>
      <header className={styles.head}>
        <button className={sidebar.iconButton} type="button" aria-label="Kembali ke obrolan" onClick={onBack}>
          <Icon name="arrow-left" />
        </button>
        <h2 className={sidebar.panelTitle}>Info grup</h2>
      </header>

      <div className={styles.body}>
        <div className={styles.summary}>
          <Avatar size="lg" group />
          <h2>{group.name}</h2>
          <p>Grup · {group.members.length} anggota</p>
        </div>

        {error && (
          <p className={`${styles.error} ${styles.notice}`} role="alert">
            {error}
          </p>
        )}

        <div className={styles.section}>
          <h3 className={sidebar.sectionLabel}>Pengaturan grup</h3>
          {canManage && <RenameForm key={group.name} name={group.name} busy={busy} onSave={(name) => change("", "PATCH", { name })} />}
          {canManage ? (
            <label className={styles.toggle}>
              <span>
                Hanya admin yang dapat mengirim pesan
                <span className={styles.toggleHint}>Anggota lain tetap dapat membaca pesan.</span>
              </span>
              <input
                type="checkbox"
                checked={group.adminsOnlySend}
                disabled={busy}
                onChange={(e) => change("", "PATCH", { adminsOnlySend: e.target.checked })}
              />
            </label>
          ) : (
            <p className={`${styles.notice} ${styles.toggleText}`}>
              {group.adminsOnlySend ? "Hanya admin yang dapat mengirim pesan." : "Semua anggota dapat mengirim pesan."}
            </p>
          )}
        </div>

        <div className={styles.section}>
          <h3 className={sidebar.sectionLabel}>{group.members.length} anggota</h3>
          <RowList label="Anggota grup">
            {canManage && (
              <li>
                <button className={rows.row} type="button" aria-expanded={adding} onClick={() => setAdding((v) => !v)}>
                  <span className={styles.rowIcon}>
                    <Icon name="user-plus" />
                  </span>
                  <span className={rows.main}>
                    <span className={rows.name}>Tambah anggota</span>
                  </span>
                </button>
              </li>
            )}
            {group.members.map((m) => {
              const changes = m.id === me.id ? [] : changesFor(group.myRole, m);
              return (
                <PersonRow
                  key={m.id}
                  person={m.id === me.id ? { ...m, displayName: `${m.displayName} (Anda)` } : m}
                  onOpen={changes.length > 0 ? () => setDialog({ kind: "member", member: m, changes }) : undefined}
                  action={m.role !== "member" && <span className={rows.roleTag}>{roleLabels[m.role]}</span>}
                />
              );
            })}
          </RowList>
          {adding && <AddMembers group={group} busy={busy} onAdd={(id) => change("/members", "POST", { userId: id })} />}
        </div>

        <div className={styles.section}>
          <h3 className={sidebar.sectionLabel}>Alur otomatis</h3>
          {group.workflows.length === 0 ? (
            <p className={`${styles.notice} ${styles.toggleText}`}>Belum ada alur.</p>
          ) : (
            <ul className={rows.list} aria-label="Alur otomatis">
              {group.workflows.map((w) => (
                <li key={w.id} className={styles.wfRow}>
                  <span className={styles.wfIcon}>
                    <Icon name="bulb" />
                  </span>
                  <span className={rows.main}>
                    <span className={rows.name}>{w.name}</span>
                    <span className={rows.secondary}>{actionLabels[w.action]}</span>
                  </span>
                  {canManage && (
                    <button
                      className={styles.wfDelete}
                      type="button"
                      disabled={busy}
                      aria-label={`Hapus alur ${w.name}`}
                      onClick={() => deleteWorkflow(w.id)}
                    >
                      <Icon name="trash" />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
          {canManage && <NewWorkflowForm busy={busy} onCreate={createWorkflow} />}
        </div>

        {group.myRole !== "owner" && (
          <div className={styles.section}>
            <RowList label="Tindakan grup">
              <li>
                <button className={`${rows.row} ${styles.dangerRow}`} type="button" onClick={() => setDialog({ kind: "leave" })}>
                  <span className={styles.rowIcon}>
                    <Icon name="logout" />
                  </span>
                  <span className={rows.main}>
                    <span className={rows.name}>Keluar dari grup</span>
                  </span>
                </button>
              </li>
            </RowList>
          </div>
        )}
      </div>

      <dialog
        ref={dialogRef}
        className={styles.dialog}
        aria-labelledby="group-dialog-title"
        onClose={() => setDialog(null)}
      >
        {dialog?.kind === "member" && (
          <>
            <h2 id="group-dialog-title">{dialog.member.displayName}</h2>
            <p>
              @{dialog.member.username} · {roleLabels[dialog.member.role]}
            </p>
            <div className={styles.menu}>
              {dialog.changes.map((c) => (
                <button
                  key={c.label}
                  className={c.danger ? styles.danger : styles.primary}
                  type="button"
                  disabled={busy}
                  onClick={() => change(c.path, c.method, c.body)}
                >
                  {c.label}
                </button>
              ))}
              <button className={styles.outline} type="button" onClick={() => setDialog(null)}>
                Batal
              </button>
            </div>
          </>
        )}
        {dialog?.kind === "leave" && (
          <>
            <h2 id="group-dialog-title">Keluar dari grup?</h2>
            <p>Anda tidak akan dapat membaca atau mengirim pesan di grup ini sampai admin menambahkan Anda lagi.</p>
            <div className={styles.actions}>
              <button className={styles.outline} type="button" onClick={() => setDialog(null)}>
                Batal
              </button>
              <button className={styles.danger} type="button" disabled={busy} onClick={leave}>
                Keluar
              </button>
            </div>
          </>
        )}
      </dialog>
    </section>
  );
}


function RenameForm({ name, busy, onSave }: { name: string; busy: boolean; onSave: (name: string) => void }) {
  const [draft, setDraft] = useState(name);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (draft.trim() && draft.trim() !== name) onSave(draft);
  }

  return (
    <form className={styles.rename} onSubmit={handleSubmit} noValidate>
      <Field label="Nama grup" value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={40} autoComplete="off" />
      <button className={styles.outline} type="submit" disabled={busy || !draft.trim() || draft.trim() === name}>
        Simpan
      </button>
    </form>
  );
}


function NewWorkflowForm({
  busy,
  onCreate,
}: {
  busy: boolean;
  onCreate: (body: { name: string; action: WorkflowAction; message?: string }) => void;
}) {
  const [name, setName] = useState("");
  const [action, setAction] = useState<WorkflowAction>("announce");
  const [message, setMessage] = useState("");
  const ready = name.trim() !== "" && (action !== "announce" || message.trim() !== "");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!ready) return;
    onCreate({ name, action, message: action === "announce" ? message : undefined });
    setName("");
    setMessage("");
    setAction("announce");
  }

  return (
    <form className={styles.wfForm} onSubmit={handleSubmit} noValidate>
      <Field label="Nama alur" value={name} onChange={(e) => setName(e.target.value)} maxLength={60} autoComplete="off" />
      <select
        className={styles.select}
        aria-label="Aksi alur"
        value={action}
        onChange={(e) => setAction(e.target.value as WorkflowAction)}
      >
        <option value="announce">{actionLabels.announce}</option>
        <option value="assign_runner">{actionLabels.assign_runner}</option>
      </select>
      {action === "announce" && (
        <Field label="Pesan" value={message} onChange={(e) => setMessage(e.target.value)} maxLength={2000} autoComplete="off" />
      )}
      <button className={styles.outline} type="submit" disabled={busy || !ready}>
        Tambah alur
      </button>
    </form>
  );
}


function AddMembers({ group, busy, onAdd }: { group: Group; busy: boolean; onAdd: (userId: number) => void }) {
  const { contacts, retry } = useContacts();
  const inGroup = new Set(group.members.map((m) => m.id));
  const candidates = contacts.status === "ready" ? { ...contacts, data: contacts.data.filter((c) => !inGroup.has(c.id)) } : contacts;

  return (
    <ContactList contacts={candidates} onRetry={retry} emptyText="Semua kontak Anda sudah ada di grup ini.">
      {(people) => (
        <RowList label="Kontak yang dapat ditambahkan">
          {people.map((person) => (
            <PersonRow
              key={person.id}
              person={person}
              action={
                <button
                  className={rows.actionButton}
                  type="button"
                  disabled={busy}
                  aria-label={`Tambah ${person.displayName} ke grup`}
                  onClick={() => onAdd(person.id)}
                >
                  <Icon name="user-plus" />
                  Tambah
                </button>
              }
            />
          ))}
        </RowList>
      )}
    </ContactList>
  );
}
