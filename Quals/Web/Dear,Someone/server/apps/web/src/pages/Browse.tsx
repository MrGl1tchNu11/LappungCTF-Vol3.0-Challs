import { type FormEvent, useEffect, useState } from "react";
import { Button } from "../components/Button.tsx";
import { Field } from "../components/Field.tsx";
import { Layout } from "../components/Layout.tsx";
import { MessageCard } from "../components/MessageCard.tsx";
import { type Message, fetchMessages } from "../lib/messages.ts";
import styles from "./Browse.module.css";
type State =
  | {
    status: "loading";
  }
  | {
    status: "error";
  }
  | {
    status: "ready";
    items: ReadonlyArray<Message>;
  };
export function Browse() {
  const [input, setInput] = useState("");
  const [query, setQuery] = useState("");
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    let active = true;
    setState({ status: "loading" });
    fetchMessages(query)
      .then((items) => active && setState({ status: "ready", items }))
      .catch(() => active && setState({ status: "error" }));
    return () => {
      active = false;
    };
  }, [query]);

  const onSearch = (e: FormEvent) => {
    e.preventDefault();
    setQuery(input);
  };

  return (
    <Layout active="browse">
      <section className={styles.wrap}>
        <h1 className={styles.title}>Browse</h1>
        <form className={styles.search} onSubmit={onSearch}>
          <Field
            label="Find letters for"
            placeholder="a name…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <Button type="submit">Search</Button>
        </form>

        {state.status === "loading" && (
          <p className={styles.note}>loading letters…</p>
        )}
        {state.status === "error" && (
          <p className={styles.note}>something went wrong. please try again.</p>
        )}
        {state.status === "ready" &&
          (state.items.length === 0 ? (
            <p className={styles.note}>
              no letters found{query && ` for “${query}”`}.
            </p>
          ) : (
            <div className={styles.grid}>
              {state.items.map((m) => (
                <MessageCard
                  key={m.id}
                  id={m.id}
                  recipient={m.recipient}
                  text={m.body}
                />
              ))}
            </div>
          ))}
      </section>
    </Layout>
  );
}
