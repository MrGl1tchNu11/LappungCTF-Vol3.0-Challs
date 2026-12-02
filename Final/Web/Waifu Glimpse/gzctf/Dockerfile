# GZCTF image: app + reviewer bot in one container (GZCTF runs one image per team).
# Build from the "Waifu Glimpse" folder:  docker build -f gzctf/Dockerfile -t lappung/web-waifu-glimpse:v1 .
FROM node:22 AS build
WORKDIR /app
COPY server/package*.json ./
RUN npm ci
COPY server/tsconfig.json ./
COPY server/src ./src
COPY server/scripts ./scripts
RUN npm run build && npm prune --omit=dev

FROM node:22-slim
ENV NODE_ENV=production \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
WORKDIR /app/bot
COPY server/bot/package*.json ./
RUN npm ci --omit=dev \
 && npx playwright install --with-deps chromium \
 && chmod -R a+rX /ms-playwright
COPY server/bot/bot.js server/bot/index.js ./

WORKDIR /app
COPY --from=build /app/package*.json ./
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY gzctf/entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh && mkdir -p database && chown node:node database

# same settings as server/.env, with the bot and the app talking over loopback
ENV PORT=3000 \
    BOT_PORT=3001 \
    DATABASE_PATH=/app/database/waifuglimpse.db \
    CHALLENGE_ORIGIN=http://127.0.0.1:3000 \
    BOT_URL=http://127.0.0.1:3001 \
    REVIEW_REQUEST_TIMEOUT_MS=30000 \
    REVIEWER_USERNAME=reviewer \
    REVIEW_NAV_TIMEOUT_MS=10000 \
    REVIEW_WAIT_MS=6000 \
    REVIEW_RATELIMIT_WINDOW_MS=60000 \
    REVIEW_RATELIMIT_MAX=5

USER node
EXPOSE 3000
ENTRYPOINT ["/entrypoint.sh"]
