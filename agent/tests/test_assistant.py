from agent.assistant import INSTRUCTIONS, create_agent
from agent.backoffice import Backoffice
from agent.tools import create_tools
from tests.fakes import FakeChatClient, make_test_filer


def test_create_agent_names_agent_assistant() -> None:
    """エージェントを作ったとき、名前が assistant になること"""
    # ---------------------
    # Arrange
    # ---------------------
    client = FakeChatClient()

    # ---------------------
    # Act
    # ---------------------
    agent = create_agent(client)

    # ---------------------
    # Assert
    # ---------------------
    assert agent.name == "assistant"


def test_create_agent_uses_instructions() -> None:
    """エージェントを作ったとき、指示文に INSTRUCTIONS が使われること"""
    # ---------------------
    # Arrange
    # ---------------------
    client = FakeChatClient()

    # ---------------------
    # Act
    # ---------------------
    agent = create_agent(client)

    # ---------------------
    # Assert
    # ---------------------
    assert agent.default_options.get("instructions") == INSTRUCTIONS


def test_create_agent_uses_given_tools() -> None:
    """ツールを渡してエージェントを作ったとき、そのツールを使えること"""
    # ---------------------
    # Arrange
    # ---------------------
    client = FakeChatClient()
    tools = create_tools(Backoffice("http://backoffice"), make_test_filer())

    # ---------------------
    # Act
    # ---------------------
    agent = create_agent(client, tools)

    # ---------------------
    # Assert
    # ---------------------
    assert [t.name for t in agent.default_options.get("tools", [])] == [
        "list_application_types",
        "get_application_form",
        "submit_application",
        "create_certificate",
    ]


def test_instructions_ask_to_show_choices_as_buttons() -> None:
    """指示文が、候補を文字で挙げずに show_choices のボタンで出すよう求めていること"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    instructions = INSTRUCTIONS

    # ---------------------
    # Assert
    # ---------------------
    assert "show_choices" in instructions
    assert "名前を挙げて" not in instructions
