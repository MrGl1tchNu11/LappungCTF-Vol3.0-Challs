import { useEffect, useState } from "react";
import { Layout } from "../components/Layout.tsx";
import {
  type HistoryEntry,
  fetchHistory,
  formatDate,
} from "../lib/messages.ts";
import styles from "./History.module.css";
type State =
  | {
      status: "loading";
    }
  | {
      status: "error";
    }
  | {
      status: "ready";
      entries: ReadonlyArray<HistoryEntry>;
    };
const VERB: Record<string, string> = {
  QUARANTINED: "hidden pending review",
  REMOVED: "removed",
};
export function History() {
  const [state, setState] = useState<State>({ status: "loading" });
  useEffect(() => {
    let active = true;
    fetchHistory()
      .then((entries) => active && setState({ status: "ready", entries }))
      .catch(() => active && setState({ status: "error" }));
    return () => {
      active = false;
    };
  }, []);
  return (
    <Layout active="history">
      <section className={styles.wrap}>
        <h1 className={styles.title}>History</h1>
        <p className={styles.lede}>
          Letters that were taken down by moderation. The letters themselves are
          no longer public.
        </p>

        {state.status === "loading" && <p className={styles.note}>loading…</p>}
        {state.status === "error" && (
          <p className={styles.note}>something went wrong.</p>
        )}
        {state.status === "ready" &&
          (state.entries.length === 0 ? (
            <p className={styles.note}>nothing has been taken down.</p>
          ) : (
            <ul className={styles.list}>
              {state.entries.map((e) => (
                <li
                  key={`${e.messageId}-${e.createdAt}`}
                  className={styles.row}
                >
                  <span className={styles.who}>Dear {e.recipient}</span>
                  <span className={styles.what}>
                    {VERB[e.toStatus] ?? e.toStatus.toLowerCase()}
                  </span>
                  <span className={styles.when}>{formatDate(e.createdAt)}</span>
                  <span className={styles.ref}>ref {e.messageId}</span>
                </li>
              ))}
            </ul>
          ))}
      </section>
    </Layout>
  );
}
