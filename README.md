# copilotkit-generative-ui-sample

[CopilotKit](https://www.copilotkit.ai/) の Generative UI を試すためのサンプルアプリです。

チャットで「就労証明書がほしい」「引っ越したので住所を変えたい」のように送ると、AI が申請の種類を選び、氏名などが入ったフォームがチャットの中に出ます。入力すると確認画面が出て、申請すると受付番号が返ります。就労証明書は、申請エージェントが自治体の様式を探して書き込み、その途中経過をチャットに出しながら PDF で返します。構成は [docs/architecture.md](docs/architecture.md) を見てください。

## 構成

| フォルダ | 内容 |
| --- | --- |
| `frontend/` | 画面と Copilot Runtime。Next.js（App Router、TypeScript）、CopilotKit |
| `agent/` | エージェント。Python、Microsoft Agent Framework |
| `aimock/` | ローカルで LLM の代わりをするモックサーバー（aimock）と、その台本 |
| `backoffice/` | 社内システム（ダミー）。申請の種類、申請 API、社員情報を返す。Python、FastAPI |
| `municipality/` | 自治体サイト（ダミー）。就労証明書の様式（Excel）と、様式を探す窓口を持つ。Python、FastAPI |

## 必要なもの

- [Docker](https://www.docker.com/)（Docker Compose）
- [just](https://just.systems/)
- [bun](https://bun.sh/)
- [uv](https://docs.astral.sh/uv/)

LLM の API キーは要りません。ローカルでは、既定で aimock が LLM の代わりに返事をします。

本物の LLM で動かすときは、`.env.example` を `.env` にコピーし、`LLM_PROVIDER` と、選んだ LLM の値を入れてから起動します。

| `LLM_PROVIDER` | 入れる値 |
| --- | --- |
| `aimock`（既定） | なし |
| `openai` | `OPENAI_API_KEY`、`OPENAI_CHAT_COMPLETION_MODEL` |
| `azure` | `AZURE_OPENAI_ENDPOINT`、`AZURE_OPENAI_CHAT_COMPLETION_MODEL`（デプロイ名）、`AZURE_OPENAI_API_KEY`。`AZURE_OPENAI_API_VERSION` は任意 |
| `anthropic` | `ANTHROPIC_API_KEY`、`ANTHROPIC_CHAT_MODEL` |

> [!WARNING]
> OpenAI / Azure OpenAI / Claudeは、従量課金です。

`just test-e2e` は `.env` によらず aimock で動きます。

就労証明書の様式は、既定ではダミーの自治体サイトから探します。本物の自治体のサイトから探すときは、以下の設定が必要です。

`.env`ファイル：
- `FORM_SEARCH=brave`
- `BRAVE_SEARCH_API_KEY`にBrave Search API のキーを設定


## セットアップ

```bash
cd frontend
bun install
cd ../aimock
bun install
```

`agent/`・`backoffice/`・`municipality/` の依存は、`just` のレシピを最初に実行したときに `uv` が自動で入れます。

## アプリを起動する

```bash
just up
```

http://localhost:3000 を開きます。止めるときは `just down` を実行します。
