package chats

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"net/http"
	"slices"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/gin-gonic/gin"

	"apaakabaar/internal/apierr"
	"apaakabaar/internal/auth"
	"apaakabaar/internal/realtime"
)

const (
	pageSize     = 50
	listLimit    = 100
	maxBodyRunes = 2000
)

type Message struct {
	ID             uint64    `json:"id"`
	ConversationID uint64    `json:"conversationId"`
	SenderID       uint64    `json:"senderId"`
	SenderName     string    `json:"senderName"`
	Body           string    `json:"body"`
	CreatedAt      time.Time `json:"createdAt"`
	Deleted        bool      `json:"deleted"`
}

type DeleteEvent struct {
	Type           string `json:"type"`
	ConversationID uint64 `json:"conversationId"`
	MessageID      uint64 `json:"messageId"`
}

type Receipt struct {
	DeliveredID uint64 `json:"deliveredId"`
	ReadID      uint64 `json:"readId"`
}

type Conversation struct {
	ID          uint64     `json:"id"`
	Kind        string     `json:"kind"`
	Peer        *auth.User `json:"peer,omitempty"`
	Name        string     `json:"name,omitempty"`
	LastMessage *Message   `json:"lastMessage"`
	Receipt
}

type MessagePage struct {
	Messages []Message `json:"messages"`
	HasMore  bool      `json:"hasMore"`
	Receipt
}

type Event struct {
	Type    string  `json:"type"`
	Message Message `json:"message"`
}

type ReceiptEvent struct {
	Type           string `json:"type"`
	ConversationID uint64 `json:"conversationId"`
	Receipt
}

type openDirectRequest struct {
	UserID uint64 `json:"userId"`
}

type sendRequest struct {
	Body string `json:"body"`
}

type readRequest struct {
	MessageID uint64 `json:"messageId"`
}

type member struct {
	kind           string
	role           string
	adminsOnlySend bool
}

type handler struct {
	db  *sql.DB
	hub *realtime.Hub
}

func Routes(api *gin.RouterGroup, db *sql.DB, hub *realtime.Hub) {
	h := &handler{db: db, hub: hub}
	g := api.Group("/conversations", auth.RequireUser(db))
	g.GET("", h.list)
	g.POST("/direct", h.openDirect)
	g.GET("/:id/messages", h.messages)
	g.POST("/:id/messages", h.send)
	g.DELETE("/:id/messages/:msgId", h.deleteMessage)
	g.POST("/:id/read", h.markRead)

	gr := api.Group("/groups", auth.RequireUser(db))
	gr.POST("", h.createGroup)
	gr.GET("/:id", h.getGroup)
	gr.PATCH("/:id", h.updateGroup)
	gr.POST("/:id/members", h.addMember)
	gr.PATCH("/:id/members/:userId", h.updateMember)
	gr.DELETE("/:id/members/:userId", h.removeMember)
	gr.POST("/:id/leave", h.leaveGroup)
	gr.POST("/:id/workflows", h.createWorkflow)
	gr.DELETE("/:id/workflows/:wfId", h.deleteWorkflow)
	gr.POST("/:id/workflows/:wfId/run", h.runWorkflow)

	mod := api.Group("/moderation", auth.RequireUser(db), auth.RequireModerator(db))
	mod.GET("/conversations", h.modListConversations)
	mod.GET("/conversations/:id/messages", h.modConversationMessages)
}

func (h *handler) list(c *gin.Context) {
	ctx := c.Request.Context()
	me := auth.CurrentUser(c).ID
	rows, err := h.db.QueryContext(ctx,
		`SELECT c.id, c.kind, c.name, p.id, p.username, p.display_name,
			m.id, m.sender_id, s.display_name,
			CASE WHEN m.deleted_at IS NULL THEN m.body ELSE '' END, m.created_at, me.delivered_id,
			(SELECT MIN(delivered_id) FROM conversation_members WHERE conversation_id = c.id AND status = 'active'),
			(SELECT MIN(read_id) FROM conversation_members WHERE conversation_id = c.id AND status = 'active'),
			m.deleted_at IS NOT NULL
		FROM conversation_members me
		JOIN conversations c ON c.id = me.conversation_id
		LEFT JOIN conversation_members pm ON c.kind = 'direct' AND pm.conversation_id = c.id AND pm.user_id <> me.user_id
		LEFT JOIN users p ON p.id = pm.user_id
		LEFT JOIN messages m ON m.id = (SELECT MAX(id) FROM messages WHERE conversation_id = c.id)
		LEFT JOIN users s ON s.id = m.sender_id
		WHERE me.user_id = ? AND me.status = 'active' AND c.archived = FALSE
		ORDER BY GREATEST(COALESCE(m.created_at, me.joined_at), me.joined_at) DESC, c.id DESC
		LIMIT ?`,
		me, listLimit)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	defer rows.Close()

	conversations := []Conversation{}
	var undelivered []Message
	for rows.Next() {
		var conv Conversation
		var name, peerUsername, peerName, senderName, body *string
		var peerID, msgID, senderID *uint64
		var createdAt *time.Time
		var myDelivered uint64
		var deleted bool
		err := rows.Scan(&conv.ID, &conv.Kind, &name, &peerID, &peerUsername, &peerName,
			&msgID, &senderID, &senderName, &body, &createdAt, &myDelivered, &conv.DeliveredID, &conv.ReadID, &deleted)
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		if name != nil {
			conv.Name = *name
		}
		if peerID != nil {
			conv.Peer = &auth.User{ID: *peerID, Username: *peerUsername, DisplayName: *peerName}
		}
		if msgID != nil {
			conv.LastMessage = &Message{ID: *msgID, ConversationID: conv.ID, SenderID: *senderID,
				SenderName: *senderName, Body: *body, CreatedAt: *createdAt, Deleted: deleted}
			if *msgID > myDelivered {
				undelivered = append(undelivered, *conv.LastMessage)
			}
		}
		conversations = append(conversations, conv)
	}
	if err := rows.Err(); err != nil {
		apierr.Internal(c, err)
		return
	}

	for _, m := range undelivered {
		h.deliver(ctx, m.ConversationID, m.ID, []uint64{me})
	}
	c.JSON(http.StatusOK, conversations)
}

func (h *handler) openDirect(c *gin.Context) {
	me := auth.CurrentUser(c)
	var req openDirectRequest
	if err := c.ShouldBindJSON(&req); err != nil || req.UserID == 0 || req.UserID == me.ID {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	ctx := c.Request.Context()

	var peer auth.User
	err := h.db.QueryRowContext(ctx,
		`SELECT u.id, u.username, u.display_name
		FROM contacts k JOIN users u ON u.id = k.contact_id
		WHERE k.owner_id = ? AND k.contact_id = ?`,
		me.ID, req.UserID).Scan(&peer.ID, &peer.Username, &peer.DisplayName)
	if errors.Is(err, sql.ErrNoRows) {
		apierr.Abort(c, http.StatusForbidden, "Tambahkan sebagai kontak terlebih dahulu.")
		return
	}
	if err != nil {
		apierr.Internal(c, err)
		return
	}

	id, err := h.findOrCreateDirect(ctx, me.ID, peer.ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	last, err := h.lastMessage(ctx, id)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	receipt, err := h.receipt(ctx, id)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, Conversation{ID: id, Kind: "direct", Peer: &peer, LastMessage: last, Receipt: receipt})
}

func (h *handler) findOrCreateDirect(ctx context.Context, a, b uint64) (uint64, error) {
	tx, err := h.db.BeginTx(ctx, nil)
	if err != nil {
		return 0, err
	}
	defer tx.Rollback()

	key := fmt.Sprintf("%d:%d", min(a, b), max(a, b))

	res, err := tx.ExecContext(ctx,
		`INSERT INTO conversations (kind, direct_key) VALUES ('direct', ?) ON DUPLICATE KEY UPDATE id = LAST_INSERT_ID(id)`, key)
	if err != nil {
		return 0, err
	}
	id, err := res.LastInsertId()
	if err != nil {
		return 0, err
	}
	_, err = tx.ExecContext(ctx,
		`INSERT INTO conversation_members (conversation_id, user_id) VALUES (?, ?), (?, ?)
		ON DUPLICATE KEY UPDATE user_id = user_id`,
		id, a, id, b)
	if err != nil {
		return 0, err
	}
	return uint64(id), tx.Commit()
}

func (h *handler) messages(c *gin.Context) {
	convID, _, ok := h.requireMember(c)
	if !ok {
		return
	}
	var before uint64
	if s := c.Query("before"); s != "" {
		v, err := strconv.ParseUint(s, 10, 64)
		if err != nil || v == 0 {
			apierr.AbortField(c, http.StatusBadRequest, "before", "Kursor tidak valid.")
			return
		}
		before = v
	}

	ctx := c.Request.Context()
	rows, err := h.db.QueryContext(ctx,
		`SELECT m.id, m.conversation_id, m.sender_id, u.display_name,
			CASE WHEN m.deleted_at IS NULL THEN m.body ELSE '' END, m.created_at, m.deleted_at IS NOT NULL
		FROM messages m JOIN users u ON u.id = m.sender_id
		WHERE m.conversation_id = ? AND (? = 0 OR m.id < ?)
		ORDER BY m.id DESC
		LIMIT ?`,
		convID, before, before, pageSize+1)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	defer rows.Close()

	page := MessagePage{Messages: []Message{}}
	for rows.Next() {
		var m Message
		if err := rows.Scan(&m.ID, &m.ConversationID, &m.SenderID, &m.SenderName, &m.Body, &m.CreatedAt, &m.Deleted); err != nil {
			apierr.Internal(c, err)
			return
		}
		page.Messages = append(page.Messages, m)
	}
	if err := rows.Err(); err != nil {
		apierr.Internal(c, err)
		return
	}
	if len(page.Messages) > pageSize {
		page.Messages = page.Messages[:pageSize]
		page.HasMore = true
	}
	slices.Reverse(page.Messages)
	if page.Receipt, err = h.receipt(ctx, convID); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, page)
}

func (h *handler) send(c *gin.Context) {
	var req sendRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	body := strings.TrimSpace(req.Body)
	if body == "" || utf8.RuneCountInString(body) > maxBodyRunes {
		apierr.AbortField(c, http.StatusBadRequest, "body", "Pesan harus 1–2000 karakter.")
		return
	}
	convID, mem, ok := h.requireMember(c)
	if !ok {
		return
	}
	if mem.kind == "group" && mem.adminsOnlySend && mem.role == "member" {
		apierr.Abort(c, http.StatusForbidden, "Hanya admin yang dapat mengirim pesan ke grup ini.")
		return
	}
	ctx := c.Request.Context()

	me := auth.CurrentUser(c)
	msg := Message{
		ConversationID: convID,
		SenderID:       me.ID,
		SenderName:     me.DisplayName,
		Body:           body,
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
	reached := h.hub.Publish(members, Event{Type: "message", Message: msg})
	h.deliver(ctx, convID, msg.ID, slices.DeleteFunc(reached, func(id uint64) bool { return id == me.ID }))
	c.JSON(http.StatusCreated, msg)
}

func (h *handler) deleteMessage(c *gin.Context) {
	msgID, ok := parseID(c, "msgId", "ID pesan tidak valid.")
	if !ok {
		return
	}
	convID, _, ok := h.requireMember(c)
	if !ok {
		return
	}
	ctx := c.Request.Context()
	me := auth.CurrentUser(c).ID

	var senderID uint64
	var deletedAt *time.Time
	err := h.db.QueryRowContext(ctx,
		`SELECT sender_id, deleted_at FROM messages WHERE id = ? AND conversation_id = ?`, msgID, convID).
		Scan(&senderID, &deletedAt)
	if errors.Is(err, sql.ErrNoRows) {
		apierr.Abort(c, http.StatusNotFound, "Pesan tidak ditemukan.")
		return
	}
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	if senderID != me {
		apierr.Abort(c, http.StatusForbidden, "Hanya pengirim yang dapat menghapus pesan ini.")
		return
	}
	if deletedAt == nil {
		if _, err := h.db.ExecContext(ctx,
			`UPDATE messages SET deleted_at = ? WHERE id = ? AND deleted_at IS NULL`,
			time.Now().UTC().Truncate(time.Millisecond), msgID); err != nil {
			apierr.Internal(c, err)
			return
		}
		if members, err := h.members(ctx, convID); err == nil {
			h.hub.Publish(members, DeleteEvent{Type: "delete", ConversationID: convID, MessageID: msgID})
		}
	}
	c.JSON(http.StatusOK, Message{ID: msgID, ConversationID: convID, SenderID: me, Deleted: true})
}

func (h *handler) insertMessage(ctx context.Context, msg Message) (uint64, error) {
	tx, err := h.db.BeginTx(ctx, nil)
	if err != nil {
		return 0, err
	}
	defer tx.Rollback()
	res, err := tx.ExecContext(ctx,
		`INSERT INTO messages (conversation_id, sender_id, body, created_at) VALUES (?, ?, ?, ?)`,
		msg.ConversationID, msg.SenderID, msg.Body, msg.CreatedAt)
	if err != nil {
		return 0, err
	}
	id, err := res.LastInsertId()
	if err != nil {
		return 0, err
	}
	_, err = tx.ExecContext(ctx,
		`UPDATE conversation_members SET delivered_id = GREATEST(delivered_id, ?), read_id = GREATEST(read_id, ?)
		WHERE conversation_id = ? AND user_id = ?`,
		id, id, msg.ConversationID, msg.SenderID)
	if err != nil {
		return 0, err
	}
	return uint64(id), tx.Commit()
}

func (h *handler) markRead(c *gin.Context) {
	var req readRequest
	if err := c.ShouldBindJSON(&req); err != nil || req.MessageID == 0 {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	convID, _, ok := h.requireMember(c)
	if !ok {
		return
	}
	ctx := c.Request.Context()
	res, err := h.db.ExecContext(ctx,
		`UPDATE conversation_members
		SET read_id = GREATEST(read_id, LEAST(?, (SELECT COALESCE(MAX(id), 0) FROM messages WHERE conversation_id = ?)))
		WHERE conversation_id = ? AND user_id = ?`,
		req.MessageID, convID, convID, auth.CurrentUser(c).ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	n, err := res.RowsAffected()
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	if n > 0 {
		h.publishReceipt(ctx, convID)
	}
	c.Status(http.StatusNoContent)
}

func (h *handler) deliver(ctx context.Context, convID, msgID uint64, userIDs []uint64) {
	if len(userIDs) > 0 {
		args := []any{msgID, convID}
		for _, id := range userIDs {
			args = append(args, id)
		}
		_, err := h.db.ExecContext(ctx,
			`UPDATE conversation_members SET delivered_id = GREATEST(delivered_id, ?)
			WHERE conversation_id = ? AND user_id IN (?`+strings.Repeat(", ?", len(userIDs)-1)+`)`,
			args...)
		if err != nil {
			return
		}
	}
	h.publishReceipt(ctx, convID)
}

func (h *handler) publishReceipt(ctx context.Context, convID uint64) {
	receipt, err := h.receipt(ctx, convID)
	if err != nil {
		return
	}
	members, err := h.members(ctx, convID)
	if err != nil {
		return
	}
	h.hub.Publish(members, ReceiptEvent{Type: "receipt", ConversationID: convID, Receipt: receipt})
}

func (h *handler) receipt(ctx context.Context, convID uint64) (Receipt, error) {
	var r Receipt
	err := h.db.QueryRowContext(ctx,
		`SELECT COALESCE(MIN(delivered_id), 0), COALESCE(MIN(read_id), 0)
		FROM conversation_members WHERE conversation_id = ? AND status = 'active'`, convID).
		Scan(&r.DeliveredID, &r.ReadID)
	return r, err
}

func (h *handler) requireMember(c *gin.Context) (uint64, member, bool) {
	convID, ok := parseID(c, "id", "ID obrolan tidak valid.")
	if !ok {
		return 0, member{}, false
	}
	var m member
	err := h.db.QueryRowContext(c.Request.Context(),
		`SELECT c.kind, m.role, c.admins_only_send
		FROM conversation_members m JOIN conversations c ON c.id = m.conversation_id
		WHERE m.conversation_id = ? AND m.user_id = ? AND m.status = 'active'`,
		convID, auth.CurrentUser(c).ID).Scan(&m.kind, &m.role, &m.adminsOnlySend)
	if errors.Is(err, sql.ErrNoRows) {
		apierr.Abort(c, http.StatusNotFound, "Obrolan tidak ditemukan.")
		return 0, member{}, false
	}
	if err != nil {
		apierr.Internal(c, err)
		return 0, member{}, false
	}
	return convID, m, true
}

func parseID(c *gin.Context, param, invalidMessage string) (uint64, bool) {
	id, err := strconv.ParseUint(c.Param(param), 10, 64)
	if err != nil || id == 0 {
		apierr.Abort(c, http.StatusBadRequest, invalidMessage)
		return 0, false
	}
	return id, true
}

func (h *handler) members(ctx context.Context, convID uint64) ([]uint64, error) {
	rows, err := h.db.QueryContext(ctx,
		`SELECT user_id FROM conversation_members WHERE conversation_id = ? AND status = 'active'`, convID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var ids []uint64
	for rows.Next() {
		var id uint64
		if err := rows.Scan(&id); err != nil {
			return nil, err
		}
		ids = append(ids, id)
	}
	return ids, rows.Err()
}

func (h *handler) lastMessage(ctx context.Context, convID uint64) (*Message, error) {
	var m Message
	err := h.db.QueryRowContext(ctx,
		`SELECT m.id, m.conversation_id, m.sender_id, u.display_name,
			CASE WHEN m.deleted_at IS NULL THEN m.body ELSE '' END, m.created_at, m.deleted_at IS NOT NULL
		FROM messages m JOIN users u ON u.id = m.sender_id
		WHERE m.conversation_id = ? ORDER BY m.id DESC LIMIT 1`, convID).
		Scan(&m.ID, &m.ConversationID, &m.SenderID, &m.SenderName, &m.Body, &m.CreatedAt, &m.Deleted)
	if errors.Is(err, sql.ErrNoRows) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	return &m, nil
}
