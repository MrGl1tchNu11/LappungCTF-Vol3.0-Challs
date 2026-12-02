package chats

import (
	"net/http"

	"github.com/gin-gonic/gin"

	"apaakabaar/internal/apierr"
)

type ModConversation struct {
	ID           uint64 `json:"id"`
	Kind         string `json:"kind"`
	Name         string `json:"name,omitempty"`
	Participants string `json:"participants"`
}

func (h *handler) modListConversations(c *gin.Context) {
	rows, err := h.db.QueryContext(c.Request.Context(),
		`SELECT c.id, c.kind, COALESCE(c.name, ''),
			COALESCE(GROUP_CONCAT(u.username ORDER BY u.username SEPARATOR ', '), '')
		FROM conversations c
		LEFT JOIN conversation_members m ON m.conversation_id = c.id AND m.status = 'active'
		LEFT JOIN users u ON u.id = m.user_id
		WHERE c.archived = FALSE
		GROUP BY c.id
		ORDER BY c.id DESC
		LIMIT 100`)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	defer rows.Close()
	out := []ModConversation{}
	for rows.Next() {
		var mc ModConversation
		if err := rows.Scan(&mc.ID, &mc.Kind, &mc.Name, &mc.Participants); err != nil {
			apierr.Internal(c, err)
			return
		}
		out = append(out, mc)
	}
	if err := rows.Err(); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, out)
}

func (h *handler) modConversationMessages(c *gin.Context) {
	convID, ok := parseID(c, "id", "ID obrolan tidak valid.")
	if !ok {
		return
	}
	rows, err := h.db.QueryContext(c.Request.Context(),
		`SELECT m.id, m.conversation_id, m.sender_id, u.display_name, m.body, m.created_at, m.deleted_at IS NOT NULL
		FROM messages m JOIN users u ON u.id = m.sender_id
		WHERE m.conversation_id = ?
		ORDER BY m.id`,
		convID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	defer rows.Close()
	out := []Message{}
	for rows.Next() {
		var m Message
		if err := rows.Scan(&m.ID, &m.ConversationID, &m.SenderID, &m.SenderName, &m.Body, &m.CreatedAt, &m.Deleted); err != nil {
			apierr.Internal(c, err)
			return
		}
		out = append(out, m)
	}
	if err := rows.Err(); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, out)
}
