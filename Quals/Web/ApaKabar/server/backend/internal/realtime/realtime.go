package realtime

import (
	"context"
	"encoding/json"
	"log"
	"sync"
	"time"

	"github.com/coder/websocket"
	"github.com/gin-gonic/gin"

	"apaakabaar/internal/auth"
)

const (
	bufferSize   = 32
	pingInterval = 30 * time.Second
	writeTimeout = 5 * time.Second
)

type client struct{ events chan []byte }

type Hub struct {
	mu      sync.Mutex
	conns   map[uint64]map[*client]struct{}
	origins []string
}

func NewHub(extraOrigins ...string) *Hub {
	return &Hub{conns: map[uint64]map[*client]struct{}{}, origins: extraOrigins}
}

func (h *Hub) Publish(userIDs []uint64, event any) []uint64 {
	data, err := json.Marshal(event)
	if err != nil {
		log.Printf("realtime: encode event: %v", err)
		return nil
	}
	h.mu.Lock()
	defer h.mu.Unlock()
	var reached []uint64
	for _, id := range userIDs {
		ok := false
		for cl := range h.conns[id] {
			select {
			case cl.events <- data:
				ok = true
			default:

				h.removeLocked(id, cl)
				close(cl.events)
			}
		}
		if ok {
			reached = append(reached, id)
		}
	}
	return reached
}

func (h *Hub) Serve(c *gin.Context) {
	userID := auth.CurrentUser(c).ID
	conn, err := websocket.Accept(c.Writer, c.Request, &websocket.AcceptOptions{OriginPatterns: h.origins})
	if err != nil {
		return
	}
	defer conn.CloseNow()

	cl := &client{events: make(chan []byte, bufferSize)}
	h.mu.Lock()
	if h.conns[userID] == nil {
		h.conns[userID] = map[*client]struct{}{}
	}
	h.conns[userID][cl] = struct{}{}
	h.mu.Unlock()
	defer func() {
		h.mu.Lock()
		h.removeLocked(userID, cl)
		h.mu.Unlock()
	}()

	ctx := conn.CloseRead(context.Background())
	ping := time.NewTicker(pingInterval)
	defer ping.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case data, ok := <-cl.events:
			if !ok {
				conn.Close(websocket.StatusTryAgainLater, "terlalu lambat")
				return
			}
			if err := write(ctx, conn, data); err != nil {
				return
			}
		case <-ping.C:
			pingCtx, cancel := context.WithTimeout(ctx, writeTimeout)
			err := conn.Ping(pingCtx)
			cancel()
			if err != nil {
				return
			}
		}
	}
}

func (h *Hub) removeLocked(userID uint64, cl *client) {
	delete(h.conns[userID], cl)
	if len(h.conns[userID]) == 0 {
		delete(h.conns, userID)
	}
}

func write(ctx context.Context, conn *websocket.Conn, data []byte) error {
	ctx, cancel := context.WithTimeout(ctx, writeTimeout)
	defer cancel()
	return conn.Write(ctx, websocket.MessageText, data)
}
