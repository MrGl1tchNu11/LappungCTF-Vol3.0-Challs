import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/Button.tsx";
import { FeatureCard } from "../components/FeatureCard.tsx";
import { Layout } from "../components/Layout.tsx";
import { MessageCard } from "../components/MessageCard.tsx";
import { type Message, fetchMessages } from "../lib/messages.ts";
import styles from "./Home.module.css";
const FEATURES: ReadonlyArray<{
  title: string;
  body: string;
}> = [
    {
      title: "Write a letter",
      body: "Say what you never sent — to someone special or to your future self.",
    },
    {
      title: "Browse letters",
      body: "Search a name and read the letters left for them.",
    },
    {
      title: "Open a letter",
      body: "Tap any card to read the full letter left for that name.",
    },
  ];
export function Home() {
  const navigate = useNavigate();
  const [recent, setRecent] = useState<ReadonlyArray<Message>>([]);
  useEffect(() => {
    let active = true;
    fetchMessages()
      .then((items) => active && setRecent(items.slice(0, 4)))
      .catch(() => active && setRecent([]));
    return () => {
      active = false;
    };
  }, []);
  return (
    <Layout>
      <section className={styles.hero}>
        <h1 className={styles.title}>say what you never sent</h1>
        <p className={styles.subtitle}>
          an anonymous place for the letters that stayed in your head. write
          one, or read the ones other people couldn't send.
        </p>
        <div className={styles.cta}>
          <Button onClick={() => navigate("/submit")}>Write a letter</Button>
          <Button variant="secondary" onClick={() => navigate("/browse")}>
            Browse letters
          </Button>
        </div>
      </section>

      <section className={styles.features}>
        {FEATURES.map((f) => (
          <FeatureCard key={f.title} title={f.title} body={f.body} />
        ))}
      </section>

      {recent.length > 0 && (
        <section className={styles.recent}>
          <h2 className={styles.recentHead}>Recent letters</h2>
          <div className={styles.grid}>
            {recent.map((m) => (
              <MessageCard
                key={m.id}
                id={m.id}
                recipient={m.recipient}
                text={m.body}
              />
            ))}
          </div>
        </section>
      )}
    </Layout>
  );
}
