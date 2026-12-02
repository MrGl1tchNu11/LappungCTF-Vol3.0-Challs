package apierr

import (
	"log"
	"net/http"

	"github.com/gin-gonic/gin"
)

type body struct {
	Error string `json:"error"`
	Field string `json:"field,omitempty"`
}

func Abort(c *gin.Context, status int, message string) {
	c.AbortWithStatusJSON(status, body{Error: message})
}

func AbortField(c *gin.Context, status int, field, message string) {
	c.AbortWithStatusJSON(status, body{Error: message, Field: field})
}

func Internal(c *gin.Context, err error) {
	log.Printf("%s %s: %v", c.Request.Method, c.Request.URL.Path, err)
	Abort(c, http.StatusInternalServerError, "Terjadi kesalahan pada server.")
}
