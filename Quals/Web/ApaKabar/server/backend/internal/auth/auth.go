package auth

import (
	"crypto/rand"
	"crypto/sha256"
	"database/sql"
	"errors"
	"net/http"
	"regexp"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"

	"github.com/gin-gonic/gin"
	"github.com/go-sql-driver/mysql"
	"golang.org/x/crypto/bcrypt"

	"apaakabaar/internal/apierr"
	"apaakabaar/internal/moderation"
)

const (
	cookieName = "session"
	sessionTTL = 7 * 24 * time.Hour
	userKey    = "auth.user"

	mysqlDuplicateEntry = 1062
)

var usernamePattern = regexp.MustCompile(`^[a-z0-9_]{3,20}$`)

type User struct {
	ID          uint64 `json:"id"`
	Username    string `json:"username"`
	DisplayName string `json:"displayName"`
}

type registerRequest struct {
	Username    string `json:"username"`
	DisplayName string `json:"displayName"`
	Password    string `json:"password"`
}

type loginRequest struct {
	Username string `json:"username"`
	Password string `json:"password"`
}

type handler struct{ db *sql.DB }

func Routes(api *gin.RouterGroup, db *sql.DB) {
	h := &handler{db: db}
	api.POST("/auth/register", h.register)
	api.POST("/auth/login", h.login)
	api.POST("/auth/logout", h.logout)
	api.GET("/me", RequireUser(db), h.me)
}

func RequireUser(db *sql.DB) gin.HandlerFunc {
	return func(c *gin.Context) {
		token, err := c.Cookie(cookieName)
		if err != nil {
			apierr.Abort(c, http.StatusUnauthorized, "Silakan masuk terlebih dahulu.")
			return
		}
		hash := sha256.Sum256([]byte(token))
		var u User
		err = db.QueryRowContext(c.Request.Context(),
			`SELECT u.id, u.username, u.display_name
			FROM sessions s JOIN users u ON u.id = s.user_id
			WHERE s.token_hash = ? AND s.expires_at > ?`,
			hash[:], time.Now().UTC()).Scan(&u.ID, &u.Username, &u.DisplayName)
		if errors.Is(err, sql.ErrNoRows) {
			apierr.Abort(c, http.StatusUnauthorized, "Silakan masuk terlebih dahulu.")
			return
		}
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		c.Set(userKey, u)
		c.Next()
	}
}

func CurrentUser(c *gin.Context) User {
	return c.MustGet(userKey).(User)
}

func RequireModerator(db *sql.DB) gin.HandlerFunc {
	return func(c *gin.Context) {
		ok, err := moderation.IsModerator(c.Request.Context(), db, CurrentUser(c).ID)
		if err != nil {
			apierr.Internal(c, err)
			return
		}
		if !ok {
			apierr.Abort(c, http.StatusForbidden, "Khusus moderator.")
			return
		}
		c.Next()
	}
}

func (h *handler) register(c *gin.Context) {
	var req registerRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	u := User{
		Username:    normalizeUsername(req.Username),
		DisplayName: strings.TrimSpace(req.DisplayName),
	}
	if field, msg := validateRegistration(u.Username, u.DisplayName, req.Password); field != "" {
		apierr.AbortField(c, http.StatusBadRequest, field, msg)
		return
	}

	hash, err := bcrypt.GenerateFromPassword([]byte(req.Password), bcrypt.DefaultCost)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	res, err := h.db.ExecContext(c.Request.Context(),
		`INSERT INTO users (username, display_name, password_hash) VALUES (?, ?, ?)`,
		u.Username, u.DisplayName, hash)
	var mysqlErr *mysql.MySQLError
	if errors.As(err, &mysqlErr) && mysqlErr.Number == mysqlDuplicateEntry {
		apierr.AbortField(c, http.StatusConflict, "username", "Nama pengguna sudah dipakai.")
		return
	}
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	id, err := res.LastInsertId()
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	u.ID = uint64(id)

	if err := moderation.EnsureMember(c.Request.Context(), h.db, u.ID); err != nil {
		apierr.Internal(c, err)
		return
	}
	if err := h.startSession(c, u.ID); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusCreated, u)
}

func (h *handler) login(c *gin.Context) {
	var req loginRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		apierr.Abort(c, http.StatusBadRequest, "Permintaan tidak valid.")
		return
	}
	var u User
	var hash string
	err := h.db.QueryRowContext(c.Request.Context(),
		`SELECT id, username, display_name, password_hash FROM users WHERE username = ?`,
		normalizeUsername(req.Username)).Scan(&u.ID, &u.Username, &u.DisplayName, &hash)
	if err != nil && !errors.Is(err, sql.ErrNoRows) {
		apierr.Internal(c, err)
		return
	}
	if err != nil || bcrypt.CompareHashAndPassword([]byte(hash), []byte(req.Password)) != nil {
		apierr.Abort(c, http.StatusUnauthorized, "Nama pengguna atau kata sandi salah.")
		return
	}

	if err := h.startSession(c, u.ID); err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, u)
}

func (h *handler) logout(c *gin.Context) {
	if token, err := c.Cookie(cookieName); err == nil {
		hash := sha256.Sum256([]byte(token))
		if _, err := h.db.ExecContext(c.Request.Context(), `DELETE FROM sessions WHERE token_hash = ?`, hash[:]); err != nil {
			apierr.Internal(c, err)
			return
		}
	}
	setSessionCookie(c, "", -1)
	c.Status(http.StatusNoContent)
}

func (h *handler) me(c *gin.Context) {
	u := CurrentUser(c)
	isModerator, err := moderation.IsModerator(c.Request.Context(), h.db, u.ID)
	if err != nil {
		apierr.Internal(c, err)
		return
	}
	c.JSON(http.StatusOK, gin.H{
		"id":          u.ID,
		"username":    u.Username,
		"displayName": u.DisplayName,
		"isModerator": isModerator,
	})
}

func (h *handler) startSession(c *gin.Context, userID uint64) error {
	token := rand.Text()
	hash := sha256.Sum256([]byte(token))
	_, err := h.db.ExecContext(c.Request.Context(),
		`INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)`,
		hash[:], userID, time.Now().UTC().Add(sessionTTL))
	if err != nil {
		return err
	}
	setSessionCookie(c, token, int(sessionTTL.Seconds()))
	return nil
}

func setSessionCookie(c *gin.Context, value string, maxAge int) {
	http.SetCookie(c.Writer, &http.Cookie{
		Name:     cookieName,
		Value:    value,
		Path:     "/",
		MaxAge:   maxAge,
		HttpOnly: true,
		SameSite: http.SameSiteLaxMode,
	})
}

func normalizeUsername(s string) string {
	return strings.ToLower(strings.TrimSpace(s))
}

func validateRegistration(username, displayName, password string) (field, message string) {
	switch {
	case !usernamePattern.MatchString(username):
		return "username", "Nama pengguna harus 3–20 karakter: huruf kecil, angka, atau garis bawah."
	case displayName == "" || utf8.RuneCountInString(displayName) > 40 || strings.ContainsFunc(displayName, unicode.IsControl):
		return "displayName", "Nama harus 1–40 karakter."

	case len(password) < 8 || len(password) > 72:
		return "password", "Kata sandi harus 8–72 karakter."
	}
	return "", ""
}
