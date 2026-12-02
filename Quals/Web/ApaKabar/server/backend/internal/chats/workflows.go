package chats

import (
	"context"
	"database/sql"
	"errors"
	"net/http"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"

	"github.com/gin-gonic/gin"

	"apaakabaar/internal/apierr"
	"apaakabaar/internal/auth"
)

const (
	maxWorkflowNameRunes = 60

	actionAnnounce     = "announce"
	actionAssignRunner = "assign_runner"
)

type Workflow struct {
	ID      uint64 `json:"id"`
	Name    string `json:"name"`
	Action  string `json:"action"`
	Message string `json:"message,omitempty"`
}

type createWorkflowRequest struct {
	Name    string `json:"name"`
	Action  string `json:"action"`
	Message string `json:"message"`
}

func (h *handler) groupWorkflows(ctx context.Context, groupID uint64) ([]Workflow, error) {
	rows, err := h.db.QueryContext(ctx,
		`SELECT id, name, action, COALESCE(message, '') FROM workflows WHERE conversation_id = ? ORDER BY id`, groupID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	workflows := []Workflow{}
	for rows.Next() {
		var w Workflow
		if err := rows.Scan(&w.ID, &w.Name, &w.Action, &w.Message); err != nil {
			return nil, err
		}
		workflows = append(workflows, w)
	}
	return workflows, rows.Err()
}

func (h *handler) createWorkflow(c *gin.Context) {
	var req createWorkflowRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	name := strings.TrimSpace(req.Name)
	if name == "" || utf8.RuneCountInString(name) > maxWorkflowNameRunes || strings.ContainsFunc(name, unicode.IsControl) {
		apierr.AbortField(c, http.StatusBadRequest, "name", "Nama alur harus 1–60 karakter.")
		return
	}
	if req.Action != actionAnnounce && req.Action != actionAssignRunner {
		apierr.AbortField(c, http.StatusBadRequest, "action", "Aksi tidak dikenal.")
		return
	}
	var message any
	if req.Action == actionAnnounce {
		body := strings.TrimSpace(req.Message)
		if body == "" || utf8.RuneCountInString(body) > maxBodyRunes {
			apierr.AbortField(c, http.StatusBadRequest, "message", "Pesan harus 1–2000 karakter.")
			return
		}
		message = body
	}

	tx, groupID, actor, ok := h.beginChange(c)
	if !ok {
		return
	}
	defer tx.Rollback()
	if actor == roleMember {
		apierr.Abort(c, http.StatusForbidden, "Hanya admin grup yang dapat membuat alur.")
		return
	}
	res, err := tx.ExecContext(c.Request.Context(),
		`INSERT INTO workflows (conversation_id, name, action, message, created_by) VALUES (?, ?, ?, ?, ?)`,
		groupID, name, req.Action, message, auth.CurrentUser(c).ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	id, err := res.LastInsertId()
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	if err := tx.Commit(); err != nil {
		apierr.Internal(c, err)
		return
	}
	w := Workflow{ID: uint64(id), Name: name, Action: req.Action}
	if s, ok := message.(string); ok {
		w.Message = s
	}
	c.JSON(http.StatusCreated, w)
}

func (h *handler) deleteWorkflow(c *gin.Context) {
	wfID, ok := parseID(c, "wfId", "ID alur tidak valid.")
	if !ok {
		return
	}
	tx, groupID, actor, ok := h.beginChange(c)
	if !ok {
		return
	}
	defer tx.Rollback()
	if actor == roleMember {
		apierr.Abort(c, http.StatusForbidden, "Hanya admin grup yang dapat menghapus alur.")
		return
	}
	res, err := tx.ExecContext(c.Request.Context(),
		`DELETE FROM workflows WHERE id = ? AND conversation_id = ?`, wfID, groupID)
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
		apierr.Abort(c, http.StatusNotFound, "Alur tidak ditemukan.")
		return
	}
	if err := tx.Commit(); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.Status(http.StatusNoContent)
}

func (h *handler) runWorkflow(c *gin.Context) {
	wfID, ok := parseID(c, "wfId", "ID alur tidak valid.")
	if !ok {
		return
	}
	convID, _, ok := h.requireMember(c)
	if !ok {
		return
	}
	ctx := c.Request.Context()

	var action string
	var message sql.NullString
	var createdBy uint64
	var creatorName string
	err := h.db.QueryRowContext(ctx,
		`SELECT w.action, w.message, w.created_by, u.display_name
		FROM workflows w JOIN users u ON u.id = w.created_by
		WHERE w.id = ? AND w.conversation_id = ?`,
		wfID, convID).Scan(&action, &message, &createdBy, &creatorName)
	if errors.Is(err, sql.ErrNoRows) {
		apierr.Abort(c, http.StatusNotFound, "Alur tidak ditemukan.")
		return
	}
	if err != nil {
		apierr.Internal(c, err)
		return
	}

	switch action {
	case actionAnnounce:
		msg := Message{
			ConversationID: convID,
			SenderID:       createdBy,
			SenderName:     creatorName,
			Body:           message.String,
			CreatedAt:      time.Now().UTC().Truncate(time.Millisecond),
		}
		id, err := h.insertMessage(ctx, msg)
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		msg.ID = id
		members, err := h.members(ctx, convID)
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		h.hub.Publish(members, Event{Type: "message", Message: msg})
	case actionAssignRunner:
		runner := auth.CurrentUser(c).ID
		_, err := h.db.ExecContext(ctx,
			`UPDATE conversation_members SET role = 'admin'
			WHERE conversation_id = ? AND user_id = ? AND status = 'active' AND role <> 'owner'`,
			convID, runner)
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		h.publishGroup(ctx, convID)
	}

	g, err := h.loadGroup(ctx, convID, auth.CurrentUser(c).ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, g)
}
