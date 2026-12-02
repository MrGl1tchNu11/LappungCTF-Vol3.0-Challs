import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Layout } from "../components/Layout.tsx";
import { LetterPreview } from "../components/LetterPreview.tsx";
import { type Message, fetchMessage, formatDate } from "../lib/messages.ts";
import styles from "./Detail.module.css";
type State =
  | {
    status: "loading";
  }
  | {
    status: "error";
  }
  | {
    status: "notfound";
  }
  | {
    status: "ready";
    msg: Message;
  };
export function Detail() {
  const { id = "" } = useParams();
  const [state, setState] = useState<State>({ status: "loading" });
  useEffect(() => {
    let active = true;
    setState({ status: "loading" });
    fetchMessage(id)
      .then((msg) => {
        if (!active) return;
        setState(msg ? { status: "ready", msg } : { status: "notfound" });
      })
      .catch(() => active && setState({ status: "error" }));
    return () => {
      active = false;
    };
  }, [id]);
  return (
    <Layout>
      <section className={styles.wrap}>
        {state.status === "loading" && (
          <p className={styles.note}>opening the letter…</p>
        )}
        {state.status === "error" && (
          <p className={styles.note}>something went wrong. please try again.</p>
        )}
        {state.status === "notfound" && (
          <p className={styles.note}>
            this letter isn't here — it may have been removed, or never existed.
          </p>
        )}
        {state.status === "ready" && (
          <LetterPreview
            recipient={state.msg.recipient}
            body={state.msg.body}
            pseudonym={state.msg.pseudonym}
            date={formatDate(state.msg.createdAt)}
          />
        )}
        <Link className={styles.back} to="/browse">
          ← back to browse
        </Link>
      </section>
    </Layout>
  );
}
