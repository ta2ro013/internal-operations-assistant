# このプロジェクトのコマンド集。`just --list` で一覧を表示します。
#
# TypeScript のレシピは package.json の scripts を呼びます。
# 次の名前のスクリプトを用意してください: dev, test, test:e2e, lint, format, format:check, typecheck
#
# Python のレシピは agent/ で、TypeScript のレシピは frontend/ で、aimock のレシピは aimock/ で、backoffice のレシピは backoffice/ で、municipality のレシピは municipality/ で実行します。

# コマンドの一覧を表示する
default:
    @just --list

# Lint とテストをまとめて実行する（コミット前に実行）
check: lint test

# テストを実行する（全言語）
test: test-py test-ts test-aimock test-backoffice test-municipality

# Lint、フォーマットの確認、型チェックを実行する（全言語）
lint: lint-py lint-ts lint-aimock lint-backoffice lint-municipality

# コードを整形する（全言語）
format: format-py format-ts format-aimock format-backoffice format-municipality

# テストを実行する（Python）
[working-directory: 'agent']
test-py:
    uv run pytest

# Lint、フォーマットの確認、型チェックを実行する（Python）
[working-directory: 'agent']
lint-py:
    uv run ruff check
    uv run ruff format --check
    uv run pyright

# コードを整形する（Python）
[working-directory: 'agent']
format-py:
    uv run ruff check --fix
    uv run ruff format

# テストを実行する（TypeScript）
[working-directory: 'frontend']
test-ts:
    bun run test

# Lint、フォーマットの確認、型チェックを実行する（TypeScript）
[working-directory: 'frontend']
lint-ts:
    bun run lint
    bun run format:check
    bun run typecheck

# E2E テストを実行する（Docker Compose でアプリ一式を起動する。時間がかかるので check には含めない）
[working-directory: 'frontend']
test-e2e:
    bun run test:e2e

# コードを整形する（TypeScript）
[working-directory: 'frontend']
format-ts:
    bun run format

# docs/diagrams/ の Excalidraw の図を SVG に書き出す
diagrams:
    #!/usr/bin/env bash
    set -euo pipefail
    shopt -s nullglob
    for f in docs/diagrams/*.excalidraw; do
        bunx @excalidraw/cli@1.1.2 render "$f" --out "${f%.excalidraw}.svg"
    done

# Mermaid の下書きから docs/diagrams/ に Excalidraw の図を作る（例: just diagram-from-mermaid /tmp/c1-context.mmd）
diagram-from-mermaid src:
    mkdir -p docs/diagrams
    bunx @excalidraw/cli@1.1.2 mermaid "{{src}}" --out "docs/diagrams/{{file_stem(src)}}.excalidraw"

# 開発サーバーを起動する（TypeScript）
[working-directory: 'frontend']
dev-ts:
    bun run dev

# テストを実行する（aimock の台本）
[working-directory: 'aimock']
test-aimock:
    bun run test

# Lint、フォーマットの確認、型チェックを実行する（aimock の台本）
[working-directory: 'aimock']
lint-aimock:
    bun run lint
    bun run format:check
    bun run typecheck

# コードを整形する（aimock の台本）
[working-directory: 'aimock']
format-aimock:
    bun run format

# アプリ一式を Docker Compose で起動する（http://localhost:3000）
up:
    docker compose up --build

# アプリ一式を、コードの修正がすぐ反映される開発モードで起動する（http://localhost:3000）
watch:
    docker compose -f compose.yaml -f compose.watch.yaml up --build --watch

# Docker Compose で起動したアプリ一式を止める
down:
    docker compose down

# テストを実行する（社内システム（ダミー））
[working-directory: 'backoffice']
test-backoffice:
    uv run pytest

# Lint、フォーマットの確認、型チェックを実行する（社内システム（ダミー））
[working-directory: 'backoffice']
lint-backoffice:
    uv run ruff check
    uv run ruff format --check
    uv run pyright

# コードを整形する（社内システム（ダミー））
[working-directory: 'backoffice']
format-backoffice:
    uv run ruff check --fix
    uv run ruff format

# テストを実行する（自治体サイト（ダミー））
[working-directory: 'municipality']
test-municipality:
    uv run pytest

# Lint、フォーマットの確認、型チェックを実行する（自治体サイト（ダミー））
[working-directory: 'municipality']
lint-municipality:
    uv run ruff check
    uv run ruff format --check
    uv run pyright

# コードを整形する（自治体サイト（ダミー））
[working-directory: 'municipality']
format-municipality:
    uv run ruff check --fix
    uv run ruff format
