package main

import (
	"context"
	"log"
	"net/http"
	"os"
	"time"

	"apaakabaar/internal/database"
	"apaakabaar/internal/seed"
	"apaakabaar/internal/server"
)

const devDSN = "apaakabaar:apaakabaar@tcp(127.0.0.1:3307)/apaakabaar?parseTime=true&loc=UTC"

func main() {
	addr := os.Getenv("ADDR")
	if addr == "" {
		addr = ":8080"
	}
	dsn := os.Getenv("DB_DSN")
	if dsn == "" {
		dsn = devDSN
	}

	ctx := context.Background()
	db, err := database.Open(ctx, dsn)
	if err != nil {
		log.Fatal(err)
	}
	if err := seed.Run(ctx, db); err != nil {
		log.Fatal(err)
	}

	var devOrigins []string

	if origin := os.Getenv("DEV_FRONTEND_ORIGIN"); origin != "" {
		devOrigins = append(devOrigins, origin)
	}

	srv := &http.Server{
		Addr:              addr,
		Handler:           server.NewRouter(os.Getenv("STATIC_DIR"), db, devOrigins...),
		ReadHeaderTimeout: 10 * time.Second,
	}
	log.Printf("listening on %s", addr)
	log.Fatal(srv.ListenAndServe())
}
