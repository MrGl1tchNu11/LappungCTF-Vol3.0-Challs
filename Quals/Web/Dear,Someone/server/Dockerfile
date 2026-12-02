FROM node:22-slim AS web

WORKDIR /app

COPY package.json package-lock.json ./
COPY apps/web/package.json ./apps/web/
COPY apps/api/package.json ./apps/api/

RUN npm ci

COPY tsconfig.base.json ./
COPY apps/web ./apps/web

RUN npm run build -w @sisakata/web

FROM mcr.microsoft.com/playwright:v1.64.1-jammy AS runtime

COPY --from=web /usr/local/ /usr/local/

ENV NODE_ENV=production
WORKDIR /app

COPY package.json package-lock.json ./
COPY apps/web/package.json ./apps/web/
COPY apps/api/package.json ./apps/api/

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 \
        make \
        g++ \
    && node --version \
    && npm --version \
    && npm ci --include=dev \
    && npm cache clean --force \
    && apt-get purge -y --auto-remove \
        python3 \
        make \
        g++ \
    && rm -rf /var/lib/apt/lists/*

COPY tsconfig.base.json ./
COPY apps/api ./apps/api
COPY --from=web /app/apps/web/dist ./apps/web/dist

ENV DATA_DIR=/data \
    STATIC_DIR=/app/apps/web/dist \
    API_HOST=0.0.0.0 \
    API_PORT=8080 \
    APP_ORIGIN=http://127.0.0.1:8080

RUN mkdir -p /data \
    && chown -R pwuser:pwuser /data /app

USER pwuser

EXPOSE 8080

CMD ["./node_modules/.bin/tsx", "apps/api/src/index.ts"]
