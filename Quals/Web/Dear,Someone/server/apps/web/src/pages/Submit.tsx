import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/Button.tsx";
import { Field } from "../components/Field.tsx";
import { Layout } from "../components/Layout.tsx";
import { LetterPreview } from "../components/LetterPreview.tsx";
import {
  CATEGORIES,
  type Category,
  formatDate,
  submitMessage,
} from "../lib/messages.ts";
import styles from "./Submit.module.css";

const MAX_BODY = 140;

export function Submit() {
  const navigate = useNavigate();
  const [recipient, setRecipient] = useState("");
  const [body, setBody] = useState("");
  const [pseudonym, setPseudonym] = useState("");
  const [category, setCategory] = useState<Category>("other");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const canSubmit =
    recipient.trim().length > 0 && body.trim().length > 0 && !submitting;

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setError(null);
    try {
      const msg = await submitMessage({
        recipient: recipient.trim(),
        body: body.trim(),
        category,
        pseudonym: pseudonym.trim() || undefined,
      });
      navigate(`/m/${msg.id}`);
    } catch {
      setError("couldn't send your letter. please try again.");
      setSubmitting(false);
    }
  };

  return (
    <Layout active="submit">
      <section className={styles.wrap}>
        <h1 className={styles.title}>Write a letter</h1>

        <LetterPreview
          recipient={recipient}
          body={body}
          pseudonym={pseudonym}
          date={formatDate(new Date().toISOString())}
        />

        <form className={styles.form} onSubmit={onSubmit}>
          <Field
            label="Recipient's name"
            placeholder="who is it for?"
            maxLength={40}
            value={recipient}
            onChange={(e) => setRecipient(e.target.value)}
          />
          <div>
            <Field
              label="Your letter"
              multiline
              maxLength={MAX_BODY}
              placeholder="the words you never sent…"
              value={body}
              onChange={(e) => setBody(e.target.value)}
            />
            <p className={styles.count}>
              {body.length}/{MAX_BODY}
            </p>
          </div>
          <div className={styles.selectField}>
            <label htmlFor="category">Category</label>
            <select
              id="category"
              className={styles.select}
              value={category}
              onChange={(e) => setCategory(e.target.value as Category)}
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <Field
            label="Your name (optional)"
            placeholder="signed,"
            maxLength={40}
            value={pseudonym}
            onChange={(e) => setPseudonym(e.target.value)}
          />
          {error && <p className={styles.error}>{error}</p>}
          <Button type="submit" fullWidth disabled={!canSubmit}>
            {submitting ? "sending…" : "Send letter"}
          </Button>
        </form>
      </section>
    </Layout>
  );
}
