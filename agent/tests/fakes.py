from collections.abc import AsyncIterable, Awaitable, Mapping, Sequence
from typing import Any

from agent_framework import (
    BaseChatClient,
    ChatResponse,
    ChatResponseUpdate,
    Content,
    FunctionInvocationLayer,
    Message,
    ResponseStream,
)

from agent.backoffice import Company
from agent.filing.filer import CertificateFiler
from agent.filing.search import FormCandidate


class FakeChatClient(BaseChatClient):
    """LLM を呼ばずに、決まった文を返すチャットクライアント。

    Args:
        reply (str): 返答として返す文。
    """

    def __init__(self, reply: str = "Hello!") -> None:
        super().__init__()
        self.reply = reply

    def _inner_get_response(
        self,
        *,
        messages: Sequence[Message],
        stream: bool,
        options: Mapping[str, Any],
        **kwargs: Any,
    ) -> Awaitable[ChatResponse] | ResponseStream[ChatResponseUpdate, ChatResponse]:
        if stream:

            async def _stream() -> AsyncIterable[ChatResponseUpdate]:
                yield ChatResponseUpdate(
                    role="assistant", contents=[Content.from_text(self.reply)]
                )

            return self._build_response_stream(_stream())

        async def _response() -> ChatResponse:
            return ChatResponse(
                messages=[Message(role="assistant", contents=[self.reply])]
            )

        return _response()


class FakeToolCallingChatClient(FunctionInvocationLayer, BaseChatClient):
    """LLM を呼ばずに、決まったツール呼び出しを返すチャットクライアント。

    ツールの実行と承認の扱いは、本物のクライアントと同じく FunctionInvocationLayer に任せる。

    Args:
        tool_name (str): 呼び出すツールの名前。
        arguments (str): ツールに渡す引数の JSON。
    """

    def __init__(self, tool_name: str, arguments: str) -> None:
        super().__init__()
        self.tool_name = tool_name
        self.arguments = arguments

    def _inner_get_response(
        self,
        *,
        messages: Sequence[Message],
        stream: bool,
        options: Mapping[str, Any],
        **kwargs: Any,
    ) -> Awaitable[ChatResponse] | ResponseStream[ChatResponseUpdate, ChatResponse]:
        call = Content.from_function_call(
            call_id="call-1", name=self.tool_name, arguments=self.arguments
        )
        # ツールの結果を受け取ったあとは、ツールを呼び続けないよう返事で終える
        if messages and messages[-1].role == "tool":
            call = Content.from_text("done")
        if stream:

            async def _stream() -> AsyncIterable[ChatResponseUpdate]:
                yield ChatResponseUpdate(role="assistant", contents=[call])

            return self._build_response_stream(_stream())

        async def _response() -> ChatResponse:
            return ChatResponse(messages=[Message(role="assistant", contents=[call])])

        return _response()


class _NoFormBackoffice:
    """申請エージェント用の社内システムの偽物。様式が見つからない前提で、申請だけ返す。"""

    async def certificate_application(
        self, receipt_id: str
    ) -> dict[str, str | int | None]:
        return {"municipality": "横浜市", "form_type": "自治体共通の様式"}

    async def company(self) -> Company:
        raise AssertionError("様式が見つからないので呼ばれない")

    async def put_certificate_pdf(self, receipt_id: str, pdf: bytes) -> None:
        raise AssertionError("様式が見つからないので呼ばれない")


class _NoFormSearch:
    async def search(self, municipality: str, form_type: str) -> list[FormCandidate]:
        return []


async def _never(_: Any) -> bytes:
    raise AssertionError("様式が見つからないので呼ばれない")


def make_test_filer() -> CertificateFiler:
    """外につながず、すぐ「様式が見つからない」で終わる申請エージェントを作る。"""
    return CertificateFiler(
        backoffice=_NoFormBackoffice(),
        search=_NoFormSearch(),
        download=_never,
        convert=_never,
        step_delay_seconds=0,
    )
