import pytest
from agent_framework.anthropic import AnthropicClient
from agent_framework.openai import OpenAIChatCompletionClient
from openai import AsyncAzureOpenAI

from agent.llm import create_chat_client

AIMOCK_ENV = {"AIMOCK_URL": "http://aimock:4010/v1"}
OPENAI_ENV = {
    "LLM_PROVIDER": "openai",
    "OPENAI_API_KEY": "sk-test",
    "OPENAI_CHAT_COMPLETION_MODEL": "gpt-test",
}
AZURE_ENV = {
    "LLM_PROVIDER": "azure",
    "AZURE_OPENAI_ENDPOINT": "https://example.openai.azure.com",
    "AZURE_OPENAI_CHAT_COMPLETION_MODEL": "my-deployment",
    "AZURE_OPENAI_API_KEY": "azure-key",
}
ANTHROPIC_ENV = {
    "LLM_PROVIDER": "anthropic",
    "ANTHROPIC_API_KEY": "sk-ant-test",
    "ANTHROPIC_CHAT_MODEL": "claude-test",
}


def test_default_uses_aimock() -> None:
    """LLM_PROVIDER がないとき、AIMOCK_URL の aimock を OpenAI 互換で呼ぶクライアントになること"""
    # ---------------------
    # Arrange
    # ---------------------
    env = AIMOCK_ENV

    # ---------------------
    # Act
    # ---------------------
    client = create_chat_client(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(client, OpenAIChatCompletionClient)
    assert str(client.client.base_url) == "http://aimock:4010/v1/"
    assert not isinstance(client.client, AsyncAzureOpenAI)


def test_openai_uses_given_model_and_key() -> None:
    """LLM_PROVIDER=openai のとき、OPENAI_* のモデルとキーで OpenAI を呼ぶクライアントになること"""
    # ---------------------
    # Arrange
    # ---------------------
    env = OPENAI_ENV

    # ---------------------
    # Act
    # ---------------------
    client = create_chat_client(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(client, OpenAIChatCompletionClient)
    assert client.model == "gpt-test"
    assert client.client.api_key == "sk-test"
    assert str(client.client.base_url) == "https://api.openai.com/v1/"


def test_openai_ignores_azure_settings() -> None:
    """LLM_PROVIDER=openai のとき、AZURE_OPENAI_* があっても Azure にはつながないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    env = {**AZURE_ENV, **OPENAI_ENV}

    # ---------------------
    # Act
    # ---------------------
    client = create_chat_client(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(client, OpenAIChatCompletionClient)
    assert not isinstance(client.client, AsyncAzureOpenAI)


def test_azure_uses_deployment_and_api_key() -> None:
    """LLM_PROVIDER=azure で API キーがあるとき、キーで Azure OpenAI のデプロイを呼ぶクライアントになること"""
    # ---------------------
    # Arrange
    # ---------------------
    env = AZURE_ENV

    # ---------------------
    # Act
    # ---------------------
    client = create_chat_client(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(client, OpenAIChatCompletionClient)
    assert isinstance(client.client, AsyncAzureOpenAI)
    assert client.model == "my-deployment"
    assert client.client.api_key == "azure-key"


def test_azure_without_api_key_uses_entra_id() -> None:
    """LLM_PROVIDER=azure で API キーがないとき、Entra ID のトークンで Azure OpenAI を呼ぶクライアントになること"""
    # ---------------------
    # Arrange
    # ---------------------
    env = {k: v for k, v in AZURE_ENV.items() if k != "AZURE_OPENAI_API_KEY"}

    # ---------------------
    # Act
    # ---------------------
    client = create_chat_client(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(client, OpenAIChatCompletionClient)
    assert isinstance(client.client, AsyncAzureOpenAI)
    assert client.client._azure_ad_token_provider is not None


def test_anthropic_uses_given_model() -> None:
    """LLM_PROVIDER=anthropic のとき、ANTHROPIC_* のモデルとキーで Claude を呼ぶクライアントになること"""
    # ---------------------
    # Arrange
    # ---------------------
    env = ANTHROPIC_ENV

    # ---------------------
    # Act
    # ---------------------
    client = create_chat_client(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(client, AnthropicClient)
    assert client.model == "claude-test"


@pytest.mark.parametrize(
    ("env", "missing"),
    [
        ({}, "AIMOCK_URL"),
        ({**OPENAI_ENV, "OPENAI_API_KEY": ""}, "OPENAI_API_KEY"),
        (
            {**OPENAI_ENV, "OPENAI_CHAT_COMPLETION_MODEL": ""},
            "OPENAI_CHAT_COMPLETION_MODEL",
        ),
        ({**AZURE_ENV, "AZURE_OPENAI_ENDPOINT": ""}, "AZURE_OPENAI_ENDPOINT"),
        (
            {**AZURE_ENV, "AZURE_OPENAI_CHAT_COMPLETION_MODEL": ""},
            "AZURE_OPENAI_CHAT_COMPLETION_MODEL",
        ),
        ({**ANTHROPIC_ENV, "ANTHROPIC_API_KEY": ""}, "ANTHROPIC_API_KEY"),
        ({**ANTHROPIC_ENV, "ANTHROPIC_CHAT_MODEL": ""}, "ANTHROPIC_CHAT_MODEL"),
    ],
)
def test_missing_setting_raises_with_its_name(
    env: dict[str, str], missing: str
) -> None:
    """選んだ LLM に要る値が空のとき、その環境変数の名前を挙げてエラーにすること"""
    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(ValueError, match=missing):
        create_chat_client(env)


def test_unknown_provider_raises() -> None:
    """LLM_PROVIDER が知らない値のとき、選べる値を挙げてエラーにすること"""
    # ---------------------
    # Arrange
    # ---------------------
    env = {**AIMOCK_ENV, "LLM_PROVIDER": "gemini"}

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(ValueError, match="aimock, openai, azure, anthropic"):
        create_chat_client(env)
