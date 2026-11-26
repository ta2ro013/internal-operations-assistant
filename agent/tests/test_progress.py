import asyncio

from ag_ui.core import ActivitySnapshotEvent
from agent_framework import FunctionInvocationContext, tool
from fastapi.testclient import TestClient

from agent.app import create_app
from agent.assistant import create_agent
from tests.fakes import FakeToolCallingChatClient


@tool
async def slow_tool(ctx: FunctionInvocationContext) -> str:
    """途中経過を流してから、少し待って返すツール"""
    ctx.kwargs["emit_event"](
        ActivitySnapshotEvent(
            message_id="progress-1", activity_type="test_progress", content={}
        )
    )
    await asyncio.sleep(0.05)
    return "finished"


def test_events_from_running_tool_arrive_before_tool_result() -> None:
    """ツールが実行中にイベントを流したとき、そのイベントがツールの結果より前に届くこと"""
    # ---------------------
    # Arrange
    # ---------------------
    chat_client = FakeToolCallingChatClient("slow_tool", "{}")
    client = TestClient(create_app(create_agent(chat_client, [slow_tool])))
    run_input = {
        "threadId": "thread-1",
        "runId": "run-1",
        "messages": [{"id": "msg-1", "role": "user", "content": "進めて"}],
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
    assert "ACTIVITY_SNAPSHOT" in response.text
    assert response.text.index("ACTIVITY_SNAPSHOT") < response.text.index(
        "TOOL_CALL_RESULT"
    )
