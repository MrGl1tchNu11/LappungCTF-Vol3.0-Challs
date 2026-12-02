import styles from "./LetterPreview.module.css";
export function LetterPreview({
  recipient,
  body,
  pseudonym,
  date,
}: {
  recipient: string;
  body: string;
  pseudonym?: string | null;
  date?: string;
}) {
  return (
    <article className={styles.letter}>
      <p className={styles.open}>
        Dear{" "}
        <span className={styles.name}>{recipient.trim() || "someone"}</span>,
      </p>
      <p className={styles.text}>{body.trim() || "your letter…"}</p>
      <footer className={styles.foot}>
        <span className={styles.sign}>— {pseudonym?.trim() || "you"}</span>
        {date && <span className={styles.date}>{date}</span>}
      </footer>
    </article>
  );
}
