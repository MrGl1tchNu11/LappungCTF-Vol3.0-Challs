FROM oven/bun:1.4.3 AS frontend
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /src
COPY frontend/package.json frontend/bun.lock ./
RUN bun install --frozen-lockfile
COPY frontend/ ./
RUN bun run build

FROM golang:1.26-alpine AS backend
WORKDIR /src
COPY backend/go.mod backend/go.sum ./
RUN go mod download
COPY backend/ ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/server ./cmd/server

FROM mysql:8.4
COPY --chmod=644 deploy/my.cnf /etc/mysql/conf.d/apaakabaar.cnf
COPY --chmod=755 deploy/entrypoint.sh /app/entrypoint.sh
COPY --from=backend /out/server /app/server
COPY --from=frontend /src/out /app/public
ENV ADDR=:8080 STATIC_DIR=/app/public GIN_MODE=release MYSQL_RANDOM_ROOT_PASSWORD=yes
ENV MYSQL_DATABASE=apaakabaar MYSQL_USER=apaakabaar MYSQL_PASSWORD=apaakabaar \
    DB_DSN="apaakabaar:apaakabaar@tcp(127.0.0.1:3306)/apaakabaar?parseTime=true&loc=UTC"
EXPOSE 8080
ENTRYPOINT ["/app/entrypoint.sh"]
