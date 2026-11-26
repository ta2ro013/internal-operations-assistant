FROM oven/bun:1.4.2-slim AS deps

WORKDIR /app
COPY package.json bun.lock ./
RUN bun install --frozen-lockfile

# just watch で使う開発サーバー。コードは docker compose watch がコンテナに同期する
FROM deps AS dev
# next dev は Bun の上だと Turbopack の外部モジュール（pino など）を読み込めず API が 500 になるので、本物の Node で動かす
COPY --from=node:24.21.0-slim /usr/local/bin/node /usr/local/bin/node
COPY . .
ENV PORT=3000
EXPOSE 3000
CMD ["bun", "run", "dev"]

# 本番用（just up・E2E・Azure）。target を指定しなければ、この最後のステージが使われる
FROM deps AS prod
COPY . .
RUN bun run build

ENV PORT=3000
EXPOSE 3000
CMD ["bun", "run", "start"]
