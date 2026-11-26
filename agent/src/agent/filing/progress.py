from typing import Literal, TypedDict
from uuid import uuid4

from ag_ui.core import ActivitySnapshotEvent

from agent.progress import EmitEvent

STEP_LABELS = [
    "様式を探す",
    "様式をダウンロードする",
    "様式の内容を確認する",
    "担当部署が内容を確認する",
    "証明書を作成する",
    "PDF に変換する",
]

StepStatus = Literal["pending", "running", "done", "failed"]


class Step(TypedDict):
    """進捗カードの1つの手順。

    Attributes:
        label (str): 手順の名前。
        status (StepStatus): 手順の状態。
        detail (str | None): 手順の今の様子（「横浜市の様式を探しています」など）。
    """

    label: str
    status: StepStatus
    detail: str | None


class CertificateProgress:
    """就労証明書を作る手順の進み具合を、AG-UI のアクティビティ（進捗カード）として流す。

    同じ messageId で流し直すので、画面では1枚のカードが更新される。

    Args:
        emit_event (EmitEvent): イベントを流す関数。
    """

    def __init__(self, emit_event: EmitEvent) -> None:
        self._emit_event = emit_event
        self._message_id = f"certificate-progress-{uuid4()}"
        self._steps: list[Step] = [
            {"label": label, "status": "pending", "detail": None}
            for label in STEP_LABELS
        ]
        self._pdf_url: str | None = None
        self._warning: str | None = None
        self._error: str | None = None

    def start(self, index: int, detail: str | None) -> None:
        """手順を実行中にする。"""
        self._update(index, "running", detail)

    def reset(self, index: int) -> None:
        """手順を待ちに戻す。次の候補でやり直すとき、途中まで進んだ手順を戻すために使う。"""
        self._update(index, "pending", None)

    def done(self, index: int, detail: str | None) -> None:
        """手順を済みにする。"""
        self._update(index, "done", detail)

    def fail(self, index: int, error: str) -> None:
        """手順を失敗にし、理由を出す。"""
        self._error = error
        self._update(index, "failed", error)

    def finish(self, pdf_url: str, warning: str | None = None) -> None:
        """すべての手順を済みにし、PDF の URL と、あれば注意を出す。"""
        for step in self._steps:
            step["status"] = "done"
        self._pdf_url = pdf_url
        self._warning = warning
        self._emit()

    def _update(self, index: int, status: StepStatus, detail: str | None) -> None:
        self._steps[index]["status"] = status
        self._steps[index]["detail"] = detail
        self._emit()

    def _emit(self) -> None:
        self._emit_event(
            ActivitySnapshotEvent(
                message_id=self._message_id,
                activity_type="certificate_progress",
                content={
                    "steps": [dict(step) for step in self._steps],
                    "pdfUrl": self._pdf_url,
                    "error": self._error,
                    "warning": self._warning,
                },
            )
        )
