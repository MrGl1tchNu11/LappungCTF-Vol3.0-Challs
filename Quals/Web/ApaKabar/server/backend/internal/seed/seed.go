package seed

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"math/rand/v2"
	"os"
	"time"

	"apaakabaar/internal/moderation"
)

const defaultFlag = "LAPPUNGCTF{local_test_flag}"

const LockedPasswordHash = "!"

var users = []struct{ username, displayName string }{
	{"marys", "Maryss 5201314"},
	{"arthur", "Arthur Syatinel"},
	{"leon", "Leon Noah"},
	{"darel", "darel the great"},
}

var communityStaff = map[string]string{
	"arthur": "owner",
	"marys":  "admin",
	"leon":   "member",
	"darel":  "member",
}

func Run(ctx context.Context, db *sql.DB) error {
	for _, u := range users {
		_, err := db.ExecContext(ctx,
			`INSERT INTO users (username, display_name, password_hash) VALUES (?, ?, ?)
			ON DUPLICATE KEY UPDATE id = id`,
			u.username, u.displayName, LockedPasswordHash)
		if err != nil {
			return fmt.Errorf("seed user %s: %w", u.username, err)
		}
	}
	if err := community(ctx, db); err != nil {
		return err
	}
	return target(ctx, db)
}

func target(ctx context.Context, db *sql.DB) error {
	flag := os.Getenv("GZCTF_FLAG")
	if flag == "" {
		flag = defaultFlag
	}

	var targetID uint64
	switch err := db.QueryRowContext(ctx, `SELECT id FROM conversations WHERE slug = 'target'`).Scan(&targetID); {
	case err == nil:
		return nil
	case !errors.Is(err, sql.ErrNoRows):
		return fmt.Errorf("seed target lookup: %w", err)
	}

	var arthurID, marysID uint64
	if err := db.QueryRowContext(ctx, `SELECT id FROM users WHERE username = 'arthur'`).Scan(&arthurID); err != nil {
		return fmt.Errorf("seed target: arthur: %w", err)
	}
	if err := db.QueryRowContext(ctx, `SELECT id FROM users WHERE username = 'marys'`).Scan(&marysID); err != nil {
		return fmt.Errorf("seed target: marys: %w", err)
	}
	lo, hi := arthurID, marysID
	if lo > hi {
		lo, hi = hi, lo
	}

	if _, err := db.ExecContext(ctx,
		fmt.Sprintf("ALTER TABLE conversations AUTO_INCREMENT = %d", 100+rand.IntN(900))); err != nil {
		return fmt.Errorf("seed target autoinc: %w", err)
	}
	res, err := db.ExecContext(ctx,
		`INSERT INTO conversations (kind, direct_key, slug, archived) VALUES ('direct', ?, 'target', TRUE)`,
		fmt.Sprintf("%d:%d", lo, hi))
	if err != nil {
		return fmt.Errorf("seed target conversation: %w", err)
	}
	id, err := res.LastInsertId()
	if err != nil {
		return err
	}
	targetID = uint64(id)

	if _, err := db.ExecContext(ctx,
		`INSERT INTO conversation_members (conversation_id, user_id, role, status)
		SELECT ?, id, 'member', 'active' FROM users WHERE username IN ('arthur', 'marys')`,
		targetID); err != nil {
		return fmt.Errorf("seed target members: %w", err)
	}

	d1 := time.Date(2024, 4, 11, 22, 0, 0, 0, time.UTC)
	d2 := time.Date(2024, 4, 12, 19, 0, 0, 0, time.UTC)
	msgs := []struct {
		sender  uint64
		body    string
		at      time.Time
		deleted *time.Time
	}{
		{arthurID, "Nanti kalau saya libur, ini codingan ga selesai-selesai jier awowkwk", d1, nil},
		{arthurID, "Kamu tidur geh, udah malem loh ini", d1.Add(time.Minute), nil},
		{marysID, "Ga ah, kamu aja dulu kak", d1.Add(2 * time.Minute), nil},
		{arthurID, "Iya iya nanti aku tidur", d1.Add(3 * time.Minute), nil},
		{marysID, "Kak Arthur, mau liat foto tadi dong hehe", d2, nil},
		{arthurID, "Ini btw bentar biar ku-send dulu", d2.Add(time.Minute), nil},
		{marysID, "Okee", d2.Add(2 * time.Minute), nil},
		{arthurID, flag, d2.Add(3 * time.Minute), ptr(d2.Add(4 * time.Minute))},
		{marysID, "Maksudnya :) ?", d2.Add(5 * time.Minute), nil},
		{arthurID, "EH SALAH KOK ITU, BENTAR BENTAR", d2.Add(6 * time.Minute), nil},
		{marysID, "KWKWKW", d2.Add(7 * time.Minute), nil},
	}
	for _, m := range msgs {
		_, err := db.ExecContext(ctx,
			`INSERT INTO messages (conversation_id, sender_id, body, created_at, deleted_at) VALUES (?, ?, ?, ?, ?)`,
			targetID, m.sender, m.body, m.at, m.deleted)
		if err != nil {
			return fmt.Errorf("seed target message: %w", err)
		}
	}
	return nil
}

func ptr(t time.Time) *time.Time { return &t }

func community(ctx context.Context, db *sql.DB) error {
	res, err := db.ExecContext(ctx,
		`INSERT INTO conversations (kind, name, slug, admins_only_send)
		VALUES ('group', 'Creep Group', ?, TRUE)
		ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id)`,
		moderation.CommunitySlug)
	if err != nil {
		return fmt.Errorf("seed community: %w", err)
	}
	id, err := res.LastInsertId()
	if err != nil {
		return err
	}
	communityID := uint64(id)

	for username, role := range communityStaff {
		_, err := db.ExecContext(ctx,
			`INSERT INTO conversation_members (conversation_id, user_id, role, status)
			SELECT ?, id, ?, 'active' FROM users WHERE username = ?
			ON DUPLICATE KEY UPDATE role = VALUES(role), status = 'active'`,
			communityID, role, username)
		if err != nil {
			return fmt.Errorf("seed community member %s: %w", username, err)
		}
	}

	_, err = db.ExecContext(ctx,
		`INSERT INTO workflows (conversation_id, name, action, created_by)
		SELECT ?, 'Jadi Relawan Pengurus', 'assign_runner', u.id FROM users u WHERE u.username = 'arthur'
		AND NOT EXISTS (SELECT 1 FROM workflows WHERE conversation_id = ? AND action = 'assign_runner')`,
		communityID, communityID)
	if err != nil {
		return fmt.Errorf("seed community workflow: %w", err)
	}
	return nil
}
