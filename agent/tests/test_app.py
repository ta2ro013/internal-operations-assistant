import json

from fastapi.testclient import TestClient

from agent.app import create_app
from agent.assistant import create_agent
from agent.backoffice import Backoffice
from agent.tools import create_tools
from tests.fakes import FakeChatClient, FakeToolCallingChatClient, make_test_filer


def make_client(reply: str = "Hello!") -> TestClient:
    return TestClient(create_app(create_agent(FakeChatClient(reply))))


def test_health_returns_ok() -> None:
    """/health を呼んだとき、200 と status ok を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/health")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_run_streams_reply_from_chat_client() -> None:
    """AG-UI の実行依頼を送ったとき、チャットクライアントの返事がテキストのイベントで流れること"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client(reply="Hello!")
    run_input = {
        "threadId": "thread-1",
        "runId": "run-1",
        "messages": [{"id": "msg-1", "role": "user", "content": "こんにちは"}],
        "tools": [],
        "context": [],
        "state": {},
        "forwardedProps": {},
    }

    # ---------------------
    # Act
    # ---------------------
    response = client.post("/", json=run_input)

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert "TEXT_MESSAGE_CONTENT" in response.text
    assert "Hello!" in response.text


def test_run_stops_for_approval_without_confirm_changes() -> None:
    """LLM が申請送信ツールを呼んだとき、承認待ちで止まり、confirm_changes を流さないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    arguments = json.dumps(
        {"application_id": "certificate", "values": {"municipality": "横浜市"}}
    )
    chat_client = FakeToolCallingChatClient("submit_application", arguments)
    tools = create_tools(Backoffice("http://backoffice"), make_test_filer())
    client = TestClient(create_app(create_agent(chat_client, tools)))
    run_input = {
        "threadId": "thread-1",
        "runId": "run-1",
        "messages": [{"id": "msg-1", "role": "user", "content": "申請して"}],
        "tools": [],
        "context": [],
        "state": {},
        "forwardedProps": {},
    }

    # ---------------------
    # Act
    # ---------------------
    response = client.post("/", json=run_input)

    # ---------------------
    # Assert
    # ---------------------
    assert "function_approval_request" in response.text
    assert "confirm_changes" not in response.text


RECEIPT_ID = "0b6f3c1e-7a52-4d0e-9a51-3f1d2c4b5a69"


def run_create_certificate(receipt_id: str) -> str:
    """LLM が create_certificate を呼ぶ実行依頼を送り、流れてきた応答の本文を返す。"""
    chat_client = FakeToolCallingChatClient(
        "create_certificate", json.dumps({"receipt_id": receipt_id})
    )
    tools = create_tools(Backoffice("http://backoffice"), make_test_filer())
    client = TestClient(create_app(create_agent(chat_client, tools)))
    run_input = {
        "threadId": "thread-1",
        "runId": "run-1",
        "messages": [{"id": "msg-1", "role": "user", "content": "作って"}],
        "tools": [],
        "context": [],
        "state": {},
        "forwardedProps": {},
    }
    return client.post("/", json=run_input).text


def test_create_certificate_streams_progress_before_result() -> None:
    """LLM が create_certificate を呼んだとき、進捗カードのアクティビティがツールの結果より前に流れること"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    text = run_create_certificate(RECEIPT_ID)

    # ---------------------
    # Assert
    # ---------------------
    assert "certificate_progress" in text
    assert text.index("certificate_progress") < text.index("TOOL_CALL_RESULT")


def test_create_certificate_rejects_receipt_id_not_uuid() -> None:
    """LLM が UUID の形でない受付番号を渡したとき、証明書を作り始めずにツールの結果を返すこと"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    text = run_create_certificate("../company")

    # ---------------------
    # Assert
    # ---------------------
    assert "TOOL_CALL_RESULT" in text
    assert "certificate_progress" not in text
