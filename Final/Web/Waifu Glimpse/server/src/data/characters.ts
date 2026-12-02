import { existsSync } from "node:fs";
import path from "node:path";

export interface Character {
    id: string;
    name: string;
    trait: string;
    /** /img/<id>.<ext> when public/img holds a picture for it; the card falls back to the monogram */
    image?: string;
}

export const CHARACTERS: Character[] = [
    { id: "silverwolf", name: "Silverwolf", trait: "Hackers" },
    { id: "lynette", name: "Lynette", trait: "Clockwork" },
    { id: "snow", name: "Snow", trait: "Winterbound" },
    { id: "furina", name: "Furina", trait: "Performer" },
    { id: "aoi", name: "Aoi", trait: "Azure" },
    { id: "hoshino", name: "Hoshino", trait: "Stargazer" },
    { id: "mirai", name: "Mirai", trait: "Futureward" },
    { id: "rei", name: "Rei", trait: "Zero" },
    { id: "yuki", name: "Yuki", trait: "Flurry" },
    { id: "march7th", name: "March 7th", trait: "Snapshot" },
];
// card pictures: drop public/img/<id>.webp (or .png/.jpg/.jpeg/.avif) to give a character one
const IMG_DIR = path.join(__dirname, "..", "public", "img");
const IMG_EXTS = ["webp", "png", "jpg", "jpeg", "avif"];

for (const c of CHARACTERS) {
    const ext = IMG_EXTS.find((e) => existsSync(path.join(IMG_DIR, `${c.id}.${e}`)));
    if (ext) c.image = `/img/${c.id}.${ext}`;
}

const BY_ID = new Map(CHARACTERS.map((c) => [c.id, c]));

export function getCharacter(id: string): Character | undefined {
    return BY_ID.get(id);
}

export function normalizeCharacterIds(raw: unknown): string[] {
    const values = Array.isArray(raw) ? raw : raw == null ? [] : [raw];
    const picked = new Set(values.map(String));
    return CHARACTERS.filter((c) => picked.has(c.id)).map((c) => c.id);
}

export function resolveCharacters(ids: string[]): Character[] {
    return ids.map((id) => BY_ID.get(id)).filter((c): c is Character => c != null);
}
