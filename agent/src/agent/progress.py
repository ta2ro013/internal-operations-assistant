import asyncio
from collections.abc import AsyncGenerator, Callable, Mapping
from typing import Any

from ag_ui.core import BaseEvent
from agent_framework.ag_ui import AgentFrameworkAgent

EmitEvent = Callable[[BaseEvent], None]
"""ツールが実行中に AG-UI のイベントを流すための関数。ツールの ctx.kwargs["emit_event"] で受け取る"""


class ProgressAgent(AgentFrameworkAgent):
    """ツールの実行中に流したイベントを、AG-UI の応答に合流させるエージェント。

    Agent Framework のツールは、実行中にイベントを出す口を持たない。そこで、内側の run を
    別のタスクで回し、ツールがキューに入れたイベントと、内側の run のイベントを届いた順に流す。
    """

    async def run(
        self,
        input_data: dict[str, Any],
        *,
        function_invocation_kwargs: Mapping[str, Any] | None = None,
    ) -> AsyncGenerator[BaseEvent, None]:
        """AG-UI の実行依頼を受けて、イベントを流す。

        Args:
            input_data (dict[str, Any]): AG-UI の実行依頼。
            function_invocation_kwargs (Mapping[str, Any] | None): ツールに渡す値。

        Yields:
            BaseEvent: 内側の run のイベントと、ツールが流したイベント。
        """
        queue: asyncio.Queue[BaseEvent | None] = asyncio.Queue()
        emit_event: EmitEvent = queue.put_nowait
        kwargs = {**(function_invocation_kwargs or {}), "emit_event": emit_event}

        async def pump() -> None:
            try:
                async for event in super(ProgressAgent, self).run(
                    input_data, function_invocation_kwargs=kwargs
                ):
                    queue.put_nowait(event)
            finally:
                # 内側の run が終わった（失敗した）ことを伝える目印
                queue.put_nowait(None)

        task = asyncio.create_task(pump())
        try:
            while (event := await queue.get()) is not None:
                yield event
            # 内側の run が例外で終わったときは、ここで投げ直す
            await task
        finally:
            task.cancel()
