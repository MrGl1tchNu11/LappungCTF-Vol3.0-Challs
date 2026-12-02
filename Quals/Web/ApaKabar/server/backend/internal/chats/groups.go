package chats

import (
	"context"
	"database/sql"
	"errors"
	"net/http"
	"slices"
	"strings"
	"unicode"
	"unicode/utf8"

	"github.com/gin-gonic/gin"

	"apaakabaar/internal/apierr"
	"apaakabaar/internal/auth"
)

const (
	maxGroupNameRunes = 40
	maxInitialMembers = 49

	roleOwner  = "owner"
	roleAdmin  = "admin"
	roleMember = "member"
)

type Group struct {
	ID             uint64        `json:"id"`
	Name           string        `json:"name"`
	AdminsOnlySend bool          `json:"adminsOnlySend"`
	MyRole         string        `json:"myRole"`
	Members        []GroupMember `json:"members"`
	Workflows      []Workflow    `json:"workflows"`
}

type GroupMember struct {
	auth.User
	Role string `json:"role"`
}

type GroupEvent struct {
	Type           string `json:"type"`
	ConversationID uint64 `json:"conversationId"`
}

type createGroupRequest struct {
	Name      string   `json:"name"`
	MemberIDs []uint64 `json:"memberIds"`
}

type updateGroupRequest struct {
	Name           *string `json:"name"`
	AdminsOnlySend *bool   `json:"adminsOnlySend"`
}

type addMemberRequest struct {
	UserID uint64 `json:"userId"`
}

type updateMemberRequest struct {
	Role string `json:"role"`
}

var errNotMember = errors.New("not an active group member")

func validGroupName(s string) (string, bool) {
	name := strings.TrimSpace(s)
	ok := name != "" && utf8.RuneCountInString(name) <= maxGroupNameRunes && !strings.ContainsFunc(name, unicode.IsControl)
	return name, ok
}

func (h *handler) createGroup(c *gin.Context) {
	me := auth.CurrentUser(c)
	var req createGroupRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	name, ok := validGroupName(req.Name)
	if !ok {
		apierr.AbortField(c, http.StatusBadRequest, "name", "Nama grup harus 1–40 karakter.")
		return
	}
	ids := slices.Compact(slices.Sorted(slices.Values(req.MemberIDs)))
	if len(ids) == 0 || len(ids) > maxInitialMembers || ids[0] == 0 || slices.Contains(ids, me.ID) {
		apierr.AbortField(c, http.StatusBadRequest, "memberIds", "Pilih 1–49 kontak.")
		return
	}
	ctx := c.Request.Context()

	tx, err := h.db.BeginTx(ctx, nil)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	defer tx.Rollback()
	res, err := tx.ExecContext(ctx, `INSERT INTO conversations (kind, name) VALUES ('group', ?)`, name)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	id, err := res.LastInsertId()
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	groupID := uint64(id)
	_, err = tx.ExecContext(ctx,
		`INSERT INTO conversation_members (conversation_id, user_id, role) VALUES (?, ?, 'owner')`, groupID, me.ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	for _, uid := range ids {
		res, err := tx.ExecContext(ctx,
			`INSERT INTO conversation_members (conversation_id, user_id)
			SELECT ?, contact_id FROM contacts WHERE owner_id = ? AND contact_id = ?`,
			groupID, me.ID, uid)
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		n, err := res.RowsAffected()
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		if n == 0 {
			apierr.AbortField(c, http.StatusForbidden, "memberIds", "Anggota grup harus ada di kontak Anda.")
			return
		}
	}
	if err := tx.Commit(); err != nil {
		apierr.Internal(c, err)
		return
	}
	h.respondGroup(c, http.StatusCreated, groupID)
}

func (h *handler) getGroup(c *gin.Context) {
	groupID, ok := parseID(c, "id", "ID grup tidak valid.")
	if !ok {
		return
	}
	g, err := h.loadGroup(c.Request.Context(), groupID, auth.CurrentUser(c).ID)
	if errors.Is(err, errNotMember) {
		apierr.Abort(c, http.StatusNotFound, "Grup tidak ditemukan.")
		return
	}
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, g)
}

func (h *handler) updateGroup(c *gin.Context) {
	var req updateGroupRequest
	if err := c.ShouldBindJSON(&req); err != nil || (req.Name == nil && req.AdminsOnlySend == nil) {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	if req.Name != nil {
		name, ok := validGroupName(*req.Name)
		if !ok {
			apierr.AbortField(c, http.StatusBadRequest, "name", "Nama grup harus 1–40 karakter.")
			return
		}
		req.Name = &name
	}
	tx, groupID, actor, ok := h.beginChange(c)
	if !ok {
		return
	}
	defer tx.Rollback()
	if actor == roleMember {
		apierr.Abort(c, http.StatusForbidden, "Hanya admin grup yang dapat mengubah pengaturan grup.")
		return
	}
	_, err := tx.ExecContext(c.Request.Context(),
		`UPDATE conversations SET name = COALESCE(?, name), admins_only_send = COALESCE(?, admins_only_send)
		WHERE id = ?`,
		req.Name, req.AdminsOnlySend, groupID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	h.commitAndRespond(c, tx, groupID)
}

func (h *handler) addMember(c *gin.Context) {
	var req addMemberRequest
	if err := c.ShouldBindJSON(&req); err != nil || req.UserID == 0 {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	tx, groupID, actor, ok := h.beginChange(c)
	if !ok {
		return
	}
	defer tx.Rollback()
	if actor == roleMember {
		apierr.Abort(c, http.StatusForbidden, "Hanya admin grup yang dapat menambahkan anggota.")
		return
	}
	ctx := c.Request.Context()

	var isContact bool
	err := tx.QueryRowContext(ctx,
		`SELECT EXISTS (SELECT 1 FROM contacts WHERE owner_id = ? AND contact_id = ?)`,
		auth.CurrentUser(c).ID, req.UserID).Scan(&isContact)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	if !isContact {
		apierr.Abort(c, http.StatusForbidden, "Tambahkan sebagai kontak terlebih dahulu.")
		return
	}

	var last uint64
	err = tx.QueryRowContext(ctx,
		`SELECT COALESCE(MAX(id), 0) FROM messages WHERE conversation_id = ?`, groupID).Scan(&last)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	var status string
	err = tx.QueryRowContext(ctx,
		`SELECT status FROM conversation_members WHERE conversation_id = ? AND user_id = ? FOR UPDATE`,
		groupID, req.UserID).Scan(&status)
	switch {
	case errors.Is(err, sql.ErrNoRows):
		_, err = tx.ExecContext(ctx,
			`INSERT INTO conversation_members (conversation_id, user_id, delivered_id, read_id) VALUES (?, ?, ?, ?)`,
			groupID, req.UserID, last, last)
	case err == nil && status == "active":
		apierr.Abort(c, http.StatusConflict, "Sudah menjadi anggota grup.")
		return
	case err == nil:
		_, err = tx.ExecContext(ctx,
			`UPDATE conversation_members
			SET status = 'active', joined_at = CURRENT_TIMESTAMP(3), delivered_id = ?, read_id = ?
			WHERE conversation_id = ? AND user_id = ?`,
			last, last, groupID, req.UserID)
	}
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	h.commitAndRespond(c, tx, groupID)
}

func (h *handler) updateMember(c *gin.Context) {
	var req updateMemberRequest
	if err := c.ShouldBindJSON(&req); err != nil || (req.Role != roleAdmin && req.Role != roleMember) {
		apierr.AbortField(c, http.StatusBadRequest, "role", "Peran harus admin atau member.")
		return
	}
	targetID, ok := parseID(c, "userId", "ID pengguna tidak valid.")
	if !ok {
		return
	}
	if targetID == auth.CurrentUser(c).ID {
		apierr.Abort(c, http.StatusBadRequest, "Anda tidak dapat mengubah peran sendiri.")
		return
	}
	tx, groupID, actor, ok := h.beginChange(c)
	if !ok {
		return
	}
	defer tx.Rollback()
	if actor == roleMember {
		apierr.Abort(c, http.StatusForbidden, "Hanya admin grup yang dapat mengelola anggota.")
		return
	}
	target, ok := activeRole(c, tx, groupID, targetID)
	if !ok {
		return
	}
	switch {
	case target == roleOwner:
		apierr.Abort(c, http.StatusForbidden, "Peran pemilik grup tidak dapat diubah.")
		return
	case target == req.Role:
		apierr.Abort(c, http.StatusConflict, "Anggota sudah memiliki peran ini.")
		return
	case req.Role == roleMember && actor != roleOwner:
		apierr.Abort(c, http.StatusForbidden, "Hanya pemilik grup yang dapat memberhentikan admin.")
		return
	}
	_, err := tx.ExecContext(c.Request.Context(),
		`UPDATE conversation_members SET role = ? WHERE conversation_id = ? AND user_id = ?`,
		req.Role, groupID, targetID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	h.commitAndRespond(c, tx, groupID)
}

func (h *handler) removeMember(c *gin.Context) {
	targetID, ok := parseID(c, "userId", "ID pengguna tidak valid.")
	if !ok {
		return
	}
	if targetID == auth.CurrentUser(c).ID {
		apierr.Abort(c, http.StatusBadRequest, "Gunakan Keluar dari grup.")
		return
	}
	tx, groupID, actor, ok := h.beginChange(c)
	if !ok {
		return
	}
	defer tx.Rollback()
	if actor == roleMember {
		apierr.Abort(c, http.StatusForbidden, "Hanya admin grup yang dapat mengeluarkan anggota.")
		return
	}
	target, ok := activeRole(c, tx, groupID, targetID)
	if !ok {
		return
	}
	switch {
	case target == roleOwner:
		apierr.Abort(c, http.StatusForbidden, "Pemilik grup tidak dapat dikeluarkan.")
		return
	case target == roleAdmin && actor != roleOwner:
		apierr.Abort(c, http.StatusForbidden, "Hanya pemilik grup yang dapat mengeluarkan admin.")
		return
	}
	_, err := tx.ExecContext(c.Request.Context(),
		`UPDATE conversation_members SET status = 'removed' WHERE conversation_id = ? AND user_id = ?`,
		groupID, targetID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	h.commitAndRespond(c, tx, groupID, targetID)
}

func (h *handler) leaveGroup(c *gin.Context) {
	tx, groupID, actor, ok := h.beginChange(c)
	if !ok {
		return
	}
	defer tx.Rollback()
	if actor == roleOwner {
		apierr.Abort(c, http.StatusForbidden, "Pemilik grup tidak dapat keluar dari grup.")
		return
	}
	me := auth.CurrentUser(c).ID
	ctx := c.Request.Context()
	_, err := tx.ExecContext(ctx,
		`UPDATE conversation_members SET status = 'left' WHERE conversation_id = ? AND user_id = ?`, groupID, me)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	if err := tx.Commit(); err != nil {
		apierr.Internal(c, err)
		return
	}
	h.publishGroup(ctx, groupID, me)
	c.Status(http.StatusNoContent)
}

func (h *handler) beginChange(c *gin.Context) (*sql.Tx, uint64, string, bool) {
	groupID, ok := parseID(c, "id", "ID grup tidak valid.")
	if !ok {
		return nil, 0, "", false
	}
	ctx := c.Request.Context()
	tx, err := h.db.BeginTx(ctx, nil)
	if err != nil {
		apierr.Internal(c, err)
		return nil, 0, "", false
	}
	var role string
	err = tx.QueryRowContext(ctx,
		`SELECT m.role FROM conversations g
		JOIN conversation_members m ON m.conversation_id = g.id
		WHERE g.id = ? AND g.kind = 'group' AND m.user_id = ? AND m.status = 'active'
		FOR UPDATE`,
		groupID, auth.CurrentUser(c).ID).Scan(&role)
	if err != nil {
		tx.Rollback()
		if errors.Is(err, sql.ErrNoRows) {
			apierr.Abort(c, http.StatusNotFound, "Grup tidak ditemukan.")
		} else {
			apierr.Internal(c, err)
		}
		return nil, 0, "", false
	}
	return tx, groupID, role, true
}

func activeRole(c *gin.Context, tx *sql.Tx, groupID, userID uint64) (string, bool) {
	var role string
	err := tx.QueryRowContext(c.Request.Context(),
		`SELECT role FROM conversation_members
		WHERE conversation_id = ? AND user_id = ? AND status = 'active' FOR UPDATE`,
		groupID, userID).Scan(&role)
	if errors.Is(err, sql.ErrNoRows) {
		apierr.Abort(c, http.StatusNotFound, "Anggota tidak ditemukan.")
		return "", false
	}
	if err != nil {
		apierr.Internal(c, err)
		return "", false
	}
	return role, true
}

func (h *handler) commitAndRespond(c *gin.Context, tx *sql.Tx, groupID uint64, alsoNotify ...uint64) {
	if err := tx.Commit(); err != nil {
		apierr.Internal(c, err)
		return
	}
	h.respondGroup(c, http.StatusOK, groupID, alsoNotify...)
}

func (h *handler) respondGroup(c *gin.Context, status int, groupID uint64, alsoNotify ...uint64) {
	ctx := c.Request.Context()
	h.publishGroup(ctx, groupID, alsoNotify...)
	g, err := h.loadGroup(ctx, groupID, auth.CurrentUser(c).ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(status, g)
}

func (h *handler) publishGroup(ctx context.Context, groupID uint64, alsoNotify ...uint64) {
	members, err := h.members(ctx, groupID)
	if err != nil {
		return
	}
	h.hub.Publish(append(members, alsoNotify...), GroupEvent{Type: "group", ConversationID: groupID})
}

func (h *handler) loadGroup(ctx context.Context, groupID, userID uint64) (Group, error) {
	g := Group{ID: groupID, Members: []GroupMember{}, Workflows: []Workflow{}}
	err := h.db.QueryRowContext(ctx,
		`SELECT name, admins_only_send FROM conversations WHERE id = ? AND kind = 'group'`, groupID).
		Scan(&g.Name, &g.AdminsOnlySend)
	if errors.Is(err, sql.ErrNoRows) {
		return Group{}, errNotMember
	}
	if err != nil {
		return Group{}, err
	}

	rows, err := h.db.QueryContext(ctx,
		`SELECT u.id, u.username, u.display_name, m.role
		FROM conversation_members m JOIN users u ON u.id = m.user_id
		WHERE m.conversation_id = ? AND m.status = 'active'
		ORDER BY m.role, u.display_name, u.id`,
		groupID)
	if err != nil {
		return Group{}, err
	}
	defer rows.Close()
	for rows.Next() {
		var m GroupMember
		if err := rows.Scan(&m.ID, &m.Username, &m.DisplayName, &m.Role); err != nil {
			return Group{}, err
		}
		if m.ID == userID {
			g.MyRole = m.Role
		}
		g.Members = append(g.Members, m)
	}
	if err := rows.Err(); err != nil {
		return Group{}, err
	}
	if g.MyRole == "" {
		return Group{}, errNotMember
	}
	g.Workflows, err = h.groupWorkflows(ctx, groupID)
	if err != nil {
		return Group{}, err
	}
	return g, nil
}
