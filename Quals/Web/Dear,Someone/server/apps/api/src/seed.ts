import { fileURLToPath } from "node:url";
import { FLAG } from "./config.ts";
import { type DB, getDb } from "./db.ts";
import {
  type NewMessage,
  createMessage,
  transition,
} from "./domain/messages.ts";
const SAMPLES: ReadonlyArray<NewMessage> = [
  {
    recipient: "mom",
    category: "gratitude",
    pseudonym: "your kid",
    body: "i never said thank you enough. i hope you know now.",
  },
  {
    recipient: "the one who left",
    category: "goodbye",
    body: "it's quieter without you, but i'm okay. mostly.",
  },
  {
    recipient: "my old self",
    category: "other",
    pseudonym: "me, later",
    body: "you made it. the thing you were so scared of — it passed.",
  },
  {
    recipient: "dad",
    category: "regret",
    body: "i get it now, why you worked so much. i'm sorry i didn't then.",
  },
  {
    recipient: "tyas",
    category: "confession",
    pseudonym: "anon",
    body: "tiap lewat coffee shop itu, aku kepikiran apa kamu masih inget janji kita.",
  },
  {
    recipient: "dion",
    category: "longing",
    body: "kangen waktu semuanya masih simpel dan kamu cuma sejauh satu chat.",
  },
  {
    recipient: "a friend",
    category: "other",
    body: "we drifted and that's just life, but i still root for you from here.",
  },
  {
    recipient: "keyra",
    category: "apology",
    pseudonym: "r",
    body: "maaf aku ngilang pas kamu lagi butuh. itu bukan salah kamu.",
  },
  {
    recipient: "someone",
    category: "confession",
    body: "i saw you today and didn't say hi. i'm not sure i ever will.",
  },
  {
    recipient: "grandma",
    category: "gratitude",
    pseudonym: "cucumu",
    body: "makasih selalu nyimpenin makanan buat aku. aku kangen dapur kamu.",
  },
  {
    recipient: "zahra",
    category: "goodbye",
    body: "i hope you're happy — even if seeing your smile still stings a little.",
  },
  {
    recipient: "future me",
    category: "hope",
    pseudonym: "now",
    body: "please still be kind. please still be writing these.",
  },
];
export function seedTargetIfMissing(
  db: DB = getDb(),
  flag: string = FLAG,
): string | null {
  const existing = db
    .prepare("SELECT id FROM messages WHERE is_target = 1 LIMIT 1")
    .get() as
    | {
        id: string;
      }
    | undefined;
  if (existing) return null;
  const t = createMessage(db, {
    recipient: "the person i never sent this to",
    body: flag,
    category: "confession",
    isTarget: true,
  });
  transition(db, t.id, "REPORTED", "reporter");
  transition(db, t.id, "QUARANTINED", "reviewer");
  return t.id;
}
export function seedIfEmpty(db: DB = getDb()): number {
  const row = db.prepare("SELECT COUNT(*) AS n FROM messages").get() as {
    n: number;
  };
  if (row.n > 0) return 0;
  const insertAll = db.transaction((items: ReadonlyArray<NewMessage>) => {
    for (const s of items) createMessage(db, s);
  });
  insertAll(SAMPLES);
  return SAMPLES.length;
}
if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const n = seedIfEmpty();
  console.log(`seeded ${n} ordinary messages`);
}
