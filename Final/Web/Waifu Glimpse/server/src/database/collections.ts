import { db } from "./db";
import { resolveCharacters, type Character } from "../data/characters";
export interface CollectionRow {
    id: number;
    user_id: number;
    name: string;
    accent_color: string;
    bg_color: string;
    custom_css: string;
    published: number;
    created_at: string;
    updated_at: string;
}
export interface CollectionSummary extends CollectionRow {
    character_count: number;
}

const createStmt = db.prepare("INSERT INTO collections (user_id, name) VALUES (?, ?)");
const findOwnedStmt = db.prepare("SELECT * FROM collections WHERE id = ? AND user_id = ?");
const findByIdStmt = db.prepare("SELECT * FROM collections WHERE id = ?");
const updateAppearanceStmt = db.prepare("UPDATE collections SET accent_color = ?, bg_color = ?, custom_css = ?, updated_at = datetime('now') WHERE id = ?");
const listByUserStmt = db.prepare(`
  SELECT c.*,
         (SELECT count(*) FROM collection_characters cc WHERE cc.collection_id = c.id) AS character_count
  FROM collections c
  WHERE c.user_id = ?
  ORDER BY c.updated_at DESC, c.id DESC
`);
const renameStmt = db.prepare("UPDATE collections SET name = ?, updated_at = datetime('now') WHERE id = ?");
const touchStmt = db.prepare("UPDATE collections SET updated_at = datetime('now') WHERE id = ?");
const removeStmt = db.prepare("DELETE FROM collections WHERE id = ?");
const deleteCharsStmt = db.prepare("DELETE FROM collection_characters WHERE collection_id = ?");
const insertCharStmt = db.prepare("INSERT INTO collection_characters (collection_id, character_id) VALUES (?, ?)");
const charIdsStmt = db.prepare("SELECT character_id FROM collection_characters WHERE collection_id = ? ORDER BY added_at, rowid");
const findPublishedByUserStmt = db.prepare("SELECT * FROM collections WHERE user_id = ? AND published = 1");
const clearPublishedStmt = db.prepare("UPDATE collections SET published = 0, updated_at = datetime('now') WHERE user_id = ? AND published = 1");
const setPublishedStmt = db.prepare("UPDATE collections SET published = 1, updated_at = datetime('now') WHERE id = ?");
const unpublishStmt = db.prepare("UPDATE collections SET published = 0, updated_at = datetime('now') WHERE id = ?");

export function create(userId: number, name: string): number {
    return Number(createStmt.run(userId, name).lastInsertRowid);
}

export function findOwned(id: number, userId: number): CollectionRow | undefined {

    return findOwnedStmt.get(id, userId) as CollectionRow | undefined;
}
export function findById(id: number): CollectionRow | undefined {
    return findByIdStmt.get(id) as CollectionRow | undefined;
}

export function updateAppearance(id: number, accentColor: string, bgColor: string, customCss: string): void {
    updateAppearanceStmt.run(accentColor, bgColor, customCss, id);
}

export function listByUser(userId: number): CollectionSummary[] {
    return listByUserStmt.all(userId) as CollectionSummary[];
}

export function rename(id: number, name: string): void {
    renameStmt.run(name, id);
}

export function remove(id: number): void {
    removeStmt.run(id);
}

export function getCharacterIds(collectionId: number): string[] {
    return (charIdsStmt.all(collectionId) as {
        character_id: string;
    }[]).map((r) => r.character_id);
}

export function getCharacters(collectionId: number): Character[] {
    return resolveCharacters(getCharacterIds(collectionId));
}

export function findPublishedByUser(userId: number): CollectionRow | undefined {
    return findPublishedByUserStmt.get(userId) as CollectionRow | undefined;
}

const publishTxn = db.transaction((id: number, userId: number) => {
    clearPublishedStmt.run(userId);
    setPublishedStmt.run(id);
});

export function publish(id: number, userId: number): void {
    publishTxn(id, userId);
}

export function unpublish(id: number): void {
    unpublishStmt.run(id);
}

const replaceCharacters = db.transaction((collectionId: number, ids: string[]) => {
    deleteCharsStmt.run(collectionId);
    for (const id of ids)
        insertCharStmt.run(collectionId, id);
    touchStmt.run(collectionId);
});

export function setCharacters(collectionId: number, ids: string[]): void {
    replaceCharacters(collectionId, ids);
}
