FROM oven/bun:1.5.0-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY package.json bun.lock ./
RUN bun install --frozen-lockfile --production --no-cache
COPY src src
RUN bun run build
USER bun
EXPOSE 3000
HEALTHCHECK --start-period=30s --start-interval=1s CMD ["wget", "-q", "--spider", "http://127.0.0.1:3000/health"]
CMD ["bun", "src/server.ts"]
