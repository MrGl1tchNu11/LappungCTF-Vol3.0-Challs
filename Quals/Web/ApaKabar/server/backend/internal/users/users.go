package users

import (
	"database/sql"
	"errors"
	"net/http"
	"strings"
	"unicode/utf8"

	"github.com/gin-gonic/gin"

	"apaakabaar/internal/apierr"
	"apaakabaar/internal/auth"
)

const searchLimit = 20

type SearchResult struct {
	auth.User
	IsContact bool `json:"isContact"`
}

type addContactRequest struct {
	UserID uint64 `json:"userId"`
}

type handler struct{ db *sql.DB }

func Routes(api *gin.RouterGroup, db *sql.DB) {
	h := &handler{db: db}
	signedIn := api.Group("", auth.RequireUser(db))
	signedIn.GET("/users", h.search)
	signedIn.GET("/contacts", h.listContacts)
	signedIn.POST("/contacts", h.addContact)
}

var likeEscaper = strings.NewReplacer(`\`, `\\`, `%`, `\%`, `_`, `\_`)

func (h *handler) search(c *gin.Context) {
	me := auth.CurrentUser(c)
	q := strings.TrimSpace(c.Query("q"))
	if q == "" || utf8.RuneCountInString(q) > 40 {
		apierr.AbortField(c, http.StatusBadRequest, "q", "Kata kunci harus 1–40 karakter.")
		return
	}
	pattern := likeEscaper.Replace(q)
	rows, err := h.db.QueryContext(c.Request.Context(),
		`SELECT u.id, u.username, u.display_name, c.contact_id IS NOT NULL
		FROM users u
		LEFT JOIN contacts c ON c.owner_id = ? AND c.contact_id = u.id
		WHERE u.id <> ? AND (u.username LIKE ? OR u.display_name LIKE ?)
		ORDER BY u.username
		LIMIT ?`,
		me.ID, me.ID, pattern+"%", "%"+pattern+"%", searchLimit)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	defer rows.Close()

	results := []SearchResult{}
	for rows.Next() {
		var r SearchResult
		if err := rows.Scan(&r.ID, &r.Username, &r.DisplayName, &r.IsContact); err != nil {
			apierr.Internal(c, err)
			return
		}
		results = append(results, r)
	}
	if err := rows.Err(); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, results)
}

func (h *handler) listContacts(c *gin.Context) {
	rows, err := h.db.QueryContext(c.Request.Context(),
		`SELECT u.id, u.username, u.display_name
		FROM contacts c JOIN users u ON u.id = c.contact_id
		WHERE c.owner_id = ?
		ORDER BY u.display_name, u.id`,
		auth.CurrentUser(c).ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	defer rows.Close()

	contacts := []auth.User{}
	for rows.Next() {
		var u auth.User
		if err := rows.Scan(&u.ID, &u.Username, &u.DisplayName); err != nil {
			apierr.Internal(c, err)
			return
		}
		contacts = append(contacts, u)
	}
	if err := rows.Err(); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, contacts)
}

func (h *handler) addContact(c *gin.Context) {
	me := auth.CurrentUser(c)
	var req addContactRequest
	if err := c.ShouldBindJSON(&req); err != nil || req.UserID == 0 {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	if req.UserID == me.ID {
		apierr.Abort(c, http.StatusBadRequest, "Anda tidak dapat menambahkan diri sendiri.")
		return
	}

	var u auth.User
	err := h.db.QueryRowContext(c.Request.Context(),
		`SELECT id, username, display_name FROM users WHERE id = ?`, req.UserID).
		Scan(&u.ID, &u.Username, &u.DisplayName)
	if errors.Is(err, sql.ErrNoRows) {
		apierr.Abort(c, http.StatusNotFound, "Pengguna tidak ditemukan.")
		return
	}
	if err != nil {
		apierr.Internal(c, err)
		return
	}

	res, err := h.db.ExecContext(c.Request.Context(),
		`INSERT INTO contacts (owner_id, contact_id) VALUES (?, ?)
		ON DUPLICATE KEY UPDATE owner_id = owner_id`,
		me.ID, u.ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	added, err := res.RowsAffected()
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	status := http.StatusOK
	if added > 0 {
		status = http.StatusCreated
	}
	c.JSON(status, u)
}
