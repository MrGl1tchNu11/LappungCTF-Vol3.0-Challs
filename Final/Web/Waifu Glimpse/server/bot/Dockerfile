FROM node:22-slim
ENV NODE_ENV=production
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
WORKDIR /app

COPY package*.json ./
RUN npm ci --omit=dev \
 && npx playwright install --with-deps chromium \
 && chmod -R a+rX /ms-playwright

COPY bot.js index.js ./

RUN useradd -m -u 10001 bot && chown -R bot:bot /app
USER bot

EXPOSE 3001
CMD ["node", "index.js"]
