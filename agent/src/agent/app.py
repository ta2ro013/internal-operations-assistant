from agent_framework import Agent
from agent_framework.ag_ui import add_agent_framework_fastapi_endpoint
from fastapi import FastAPI

from agent.progress import ProgressAgent


def create_app(agent: Agent) -> FastAPI:
    """エージェントを AG-UI で公開するアプリを作る。

    Args:
        agent (Agent): AG-UI で公開するエージェント。

    Returns:
        FastAPI: AG-UI のエンドポイントを / に、ヘルスチェックを /health に載せたアプリ。
    """
    app = FastAPI()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    # ステップ1はログインがなく、全員を固定のデモ社員として扱うので、利用者は1人とみなす
    # 確認画面は承認が必要なツールの承認要求で出すので、合成の confirm_changes は流さない。
    # ツールが実行中に流す途中経過（進捗カード）も、応答に合流させる
    protocol_agent = ProgressAgent(agent=agent, require_confirmation=False)
    add_agent_framework_fastapi_endpoint(app, protocol_agent, "/", single_user=True)
    return app
