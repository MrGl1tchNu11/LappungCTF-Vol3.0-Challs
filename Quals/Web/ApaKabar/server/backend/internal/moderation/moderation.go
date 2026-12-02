package moderation

import (
	"context"
	"database/sql"
)

const CommunitySlug = "community"

func IsModerator(ctx context.Context, db *sql.DB, userID uint64) (bool, error) {
	var ok bool
	err := db.QueryRowContext(ctx,
		`SELECT EXISTS (
			SELECT 1 FROM conversation_members m
			JOIN conversations c ON c.id = m.conversation_id
			WHERE c.slug = ? AND m.user_id = ? AND m.status = 'active' AND m.role IN ('owner', 'admin'))`,
		CommunitySlug, userID).Scan(&ok)
	return ok, err
}

func EnsureMember(ctx context.Context, db *sql.DB, userID uint64) error {
	_, err := db.ExecContext(ctx,
		`INSERT INTO conversation_members (conversation_id, user_id, role, status)
		SELECT id, ?, 'member', 'active' FROM conversations WHERE slug = ?
		ON DUPLICATE KEY UPDATE user_id = user_id`,
		userID, CommunitySlug)
	return err
}
