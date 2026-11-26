from collections.abc import Mapping

from agent_framework import BaseChatClient
from agent_framework.anthropic import AnthropicClient
from agent_framework.openai import OpenAIChatCompletionClient
from azure.identity.aio import DefaultAzureCredential

PROVIDERS = ("aimock", "openai", "azure", "anthropic")


def _required(env: Mapping[str, str], name: str, provider: str) -> str:
    value = env.get(name, "")
    if not value:
        raise ValueError(f"LLM_PROVIDER={provider} のときは {name} を設定してください")
    return value


def create_chat_client(env: Mapping[str, str]) -> BaseChatClient:
    """環境変数 LLM_PROVIDER に合わせて、エージェントが使う LLM のクライアントを作る。

    設定はクライアントに環境変数から読ませず、ここで読んで渡す。Agent Framework の
    OpenAI のクライアントは、置いてある環境変数で OpenAI と Azure OpenAI を
    自動で切り替えるので、選んだものと違う先につながらないようにするため。

    Args:
        env (Mapping[str, str]): 環境変数。

    Returns:
        BaseChatClient: aimock・openai なら OpenAI 互換、azure なら Azure OpenAI、
            anthropic なら Claude のクライアント。

    Raises:
        ValueError: LLM_PROVIDER が知らない値のとき、または選んだ LLM に要る値がないとき。
    """
    provider = env.get("LLM_PROVIDER") or "aimock"
    if provider == "aimock":
        return OpenAIChatCompletionClient(
            "mock-model",
            api_key="dummy",
            base_url=_required(env, "AIMOCK_URL", provider),
        )
    if provider == "openai":
        return OpenAIChatCompletionClient(
            _required(env, "OPENAI_CHAT_COMPLETION_MODEL", provider),
            api_key=_required(env, "OPENAI_API_KEY", provider),
        )
    if provider == "azure":
        api_key = env.get("AZURE_OPENAI_API_KEY") or None
        return OpenAIChatCompletionClient(
            _required(env, "AZURE_OPENAI_CHAT_COMPLETION_MODEL", provider),
            azure_endpoint=_required(env, "AZURE_OPENAI_ENDPOINT", provider),
            api_version=env.get("AZURE_OPENAI_API_VERSION") or None,
            api_key=api_key,
            # キーがなければ Entra ID でつなぐ。Azure ではマネージド ID を使う
            credential=None if api_key else DefaultAzureCredential(),
        )
    if provider == "anthropic":
        return AnthropicClient(
            api_key=_required(env, "ANTHROPIC_API_KEY", provider),
            model=_required(env, "ANTHROPIC_CHAT_MODEL", provider),
        )
    raise ValueError(
        f"LLM_PROVIDER は {', '.join(PROVIDERS)} のどれかにしてください: {provider}"
    )
