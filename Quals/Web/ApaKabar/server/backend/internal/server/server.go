package server

import (
	"database/sql"
	"net/http"
	"os"
	"path"
	"path/filepath"
	"strings"

	"github.com/gin-gonic/gin"

	"apaakabaar/internal/apierr"
	"apaakabaar/internal/auth"
	"apaakabaar/internal/chats"
	"apaakabaar/internal/realtime"
	"apaakabaar/internal/users"
)

func NewRouter(staticDir string, db *sql.DB, devOrigins ...string) *gin.Engine {
	r := gin.Default()

	r.ForwardedByClientIP = false
	r.Use(func(c *gin.Context) {
		c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 1<<20)
		c.Next()
	})

	hub := realtime.NewHub(devOrigins...)
	api := r.Group("/api/v1")
	api.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"status": "ok"})
	})
	auth.Routes(api, db)
	users.Routes(api, db)
	chats.Routes(api, db, hub)
	api.GET("/ws", auth.RequireUser(db), hub.Serve)

	r.NoRoute(func(c *gin.Context) {
		method := c.Request.Method
		isPage := method == http.MethodGet || method == http.MethodHead
		if staticDir == "" || !isPage || strings.HasPrefix(c.Request.URL.Path, "/api/") {
			apierr.Abort(c, http.StatusNotFound, "Tidak ditemukan.")
			return
		}
		serveStatic(c, staticDir)
	})
	return r
}

func serveStatic(c *gin.Context, dir string) {
	root := http.Dir(dir)
	p := path.Clean("/" + c.Request.URL.Path)
	for _, name := range []string{p, p + ".html", path.Join(p, "index.html")} {
		if serveFile(c, root, name) {
			return
		}
	}
	page, err := os.ReadFile(filepath.Join(dir, "404.html"))
	if err != nil {
		c.String(http.StatusNotFound, "not found")
		return
	}
	c.Data(http.StatusNotFound, "text/html; charset=utf-8", page)
}

func serveFile(c *gin.Context, root http.Dir, name string) bool {
	f, err := root.Open(name)
	if err != nil {
		return false
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || info.IsDir() {
		return false
	}
	http.ServeContent(c.Writer, c.Request, info.Name(), info.ModTime(), f)
	return true
}
