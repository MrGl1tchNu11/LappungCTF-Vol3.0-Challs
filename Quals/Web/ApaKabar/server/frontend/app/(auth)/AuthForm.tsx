"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Field } from "@/components/ui/Field";
import { api, ApiError, type User } from "@/lib/api";
import styles from "./auth.module.css";

type FieldName = "username" | "displayName" | "password";

const copy = {
  login: {
    title: "Masuk",
    endpoint: "/auth/login",
    submit: "Masuk",
    switchPrompt: "Belum punya akun?",
    switchLabel: "Daftar",
    switchHref: "/register",
  },
  register: {
    title: "Buat akun",
    endpoint: "/auth/register",
    submit: "Daftar",
    switchPrompt: "Sudah punya akun?",
    switchLabel: "Masuk",
    switchHref: "/login",
  },
} as const;

function isFieldName(value: string | undefined): value is FieldName {
  return value === "username" || value === "displayName" || value === "password";
}

export function AuthForm({ mode }: { mode: keyof typeof copy }) {
  const router = useRouter();
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<FieldName, string>>>({});
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const text = copy[mode];

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: FieldName) => String(form.get(name) ?? "");
    const body =
      mode === "register"
        ? { username: value("username"), displayName: value("displayName"), password: value("password") }
        : { username: value("username"), password: value("password") };

    setSubmitting(true);
    setFieldErrors({});
    setFormError("");
    try {
      await api<User>(text.endpoint, { method: "POST", body });
      router.replace("/");
    } catch (err) {
      if (err instanceof ApiError && isFieldName(err.field)) {
        setFieldErrors({ [err.field]: err.message });
      } else {
        setFormError(err instanceof Error ? err.message : "Terjadi kesalahan.");
      }
      setSubmitting(false);
    }
  }


  return (
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      <h1 className={styles.title}>{text.title}</h1>
      <Field
        label="Nama pengguna"
        name="username"
        autoComplete="username"
        autoCapitalize="none"
        spellCheck={false}
        error={fieldErrors.username}
      />
      {mode === "register" && (
        <Field label="Nama" name="displayName" autoComplete="name" error={fieldErrors.displayName} />
      )}
      <Field
        label="Kata sandi"
        name="password"
        type="password"
        autoComplete={mode === "register" ? "new-password" : "current-password"}
        error={fieldErrors.password}
      />
      {formError && (
        <p className={styles.formError} role="alert">
          {formError}
        </p>
      )}
      <button className={styles.submit} type="submit" disabled={submitting}>
        {text.submit}
      </button>
      <p className={styles.switch}>
        {text.switchPrompt} <Link href={text.switchHref}>{text.switchLabel}</Link>
      </p>
    </form>
  );
}
