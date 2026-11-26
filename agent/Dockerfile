FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# 就労証明書の Excel を PDF にするための LibreOffice と、PDF で文字化けしないための日本語フォント
RUN apt-get update \
    && apt-get install -y --no-install-recommends libreoffice-calc fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

# 依存だけを先に入れて、コードの変更でキャッシュが無駄にならないようにする
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "agent.main:app", "--host", "0.0.0.0", "--port", "8000"]
