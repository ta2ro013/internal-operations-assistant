FROM oven/bun:1.4.2-slim

WORKDIR /app
COPY package.json bun.lock ./
RUN bun install --frozen-lockfile --production
COPY src ./src

ENV PORT=4010
EXPOSE 4010
CMD ["bun", "run", "src/server.ts"]
