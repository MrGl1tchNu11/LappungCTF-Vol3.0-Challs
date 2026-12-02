"use client";

import { useEffect, useState } from "react";
import { api, errorMessage, type User } from "@/lib/api";

export type Load<T> = { status: "loading" } | { status: "error"; message: string } | { status: "ready"; data: T };

export function useContacts() {
  const [contacts, setContacts] = useState<Load<User[]>>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    api<User[]>("/contacts").then(
      (data) => active && setContacts({ status: "ready", data }),
      (err: unknown) => active && setContacts({ status: "error", message: errorMessage(err) }),
    );
    return () => {
      active = false;
    };
  }, [attempt]);

  function retry() {
    setContacts({ status: "loading" });
    setAttempt((n) => n + 1);
  }

  function addLocal(added: User) {
    setContacts((prev) =>
      prev.status === "ready" && !prev.data.some((c) => c.id === added.id)
        ? { ...prev, data: [...prev.data, added].sort((a, b) => a.displayName.localeCompare(b.displayName)) }
        : prev,
    );
  }

  return { contacts, retry, addLocal };
}
