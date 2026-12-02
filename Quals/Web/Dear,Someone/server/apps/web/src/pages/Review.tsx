import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Layout } from "../components/Layout.tsx";
import { type ReviewResult, fetchReview, formatDate } from "../lib/messages.ts";
import styles from "./Review.module.css";
export function Review() {
  const { id = "" } = useParams();
  const [state, setState] = useState<
    | ReviewResult
    | {
      ok: "loading";
    }
  >({
    ok: "loading",
  });
  useEffect(() => {
    let active = true;
    setState({ ok: "loading" });
    fetchReview(id)
      .then((r) => active && setState(r))
      .catch(() => active && setState({ ok: "error" }));
    return () => {
      active = false;
    };
  }, [id]);
  return (
    <Layout>
      <section className={styles.wrap}>
        <h1 className={styles.title}>Moderation preview</h1>
        {state.ok === "loading" && <p className={styles.note}>loading…</p>}
        {state.ok === "unauthorized" && (
          <p className={styles.note}>reviewer access only.</p>
        )}
        {state.ok === "notfound" && (
          <p className={styles.note}>no message under review here.</p>
        )}
        {state.ok === "error" && (
          <p className={styles.note}>something went wrong.</p>
        )}
        {state.ok === "ready" && (
          <>
            <p className={styles.status}>status: {state.msg.status}</p>
            <article className={styles.letter}>
              <p className={styles.open}>
                Dear <span className={styles.name}>{state.msg.recipient}</span>,
              </p>

              <div
                className={styles.body}
                dangerouslySetInnerHTML={{ __html: state.msg.body }}
              />
              <footer className={styles.foot}>
                <span className={styles.sign}>
                  — {state.msg.pseudonym?.trim() || "someone"}
                </span>
                <span className={styles.date}>
                  {formatDate(state.msg.createdAt)}
                </span>
              </footer>
            </article>
          </>
        )}
      </section>
    </Layout>
  );
}
