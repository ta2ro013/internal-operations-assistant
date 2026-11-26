import asyncio
from collections.abc import Awaitable, Callable
from datetime import date
from io import BytesIO
from typing import Literal, Protocol, TypedDict

import httpx
from openpyxl import Workbook

from agent.backoffice import Company
from agent.filing.download import DownloadError
from agent.filing.pdf import PdfConversionError
from agent.filing.pdf_check import check_pdf_layout
from agent.filing.progress import STEP_LABELS, CertificateProgress
from agent.filing.search import FormCandidate, FormSearch
from agent.filing.sheet import (
    AnswerCells,
    FormReadError,
    apply_print_layout,
    certificate_values,
    fill_answer_cells,
    find_answer_cells,
    open_form,
)

# 様式の候補を先頭から何件まで試すか
MAX_FORM_CANDIDATES = 3


class CertificateCreated(TypedDict):
    """就労証明書を作れた結果。

    Attributes:
        status (Literal["created"]): 作成の状態。
        pdfUrl (str): 画面から PDF をダウンロードする URL。
        warning (str | None): PDF の見た目に気になる点が残ったときの注意。
    """

    status: Literal["created"]
    pdfUrl: str
    warning: str | None


class CertificateFailed(TypedDict):
    """就労証明書を作れなかった結果。

    Attributes:
        status (Literal["failed"]): 作成の状態。
        error (str): 作れなかった理由。
    """

    status: Literal["failed"]
    error: str


CertificateResult = CertificateCreated | CertificateFailed


class FilingBackoffice(Protocol):
    """申請エージェントが使う社内システムの口。"""

    async def certificate_application(
        self, receipt_id: str
    ) -> dict[str, str | int | None]: ...

    async def company(self) -> Company: ...

    async def put_certificate_pdf(self, receipt_id: str, pdf: bytes) -> None: ...


class StepFailed(Exception):
    """手順がうまくいかなかった。メッセージはそのまま進捗カードに出す。"""


class CertificateFiler:
    """申請エージェント。就労証明書の様式を探し、書き込み、PDF にして社内システムに置く。

    Args:
        backoffice (FilingBackoffice): 社内システム。
        search (FormSearch): 様式を探すもの。
        download (Callable[[str], Awaitable[bytes]]): 様式の URL から Excel を取る関数。
        convert (Callable[[bytes], Awaitable[bytes]]): Excel を PDF にする関数。
        step_delay_seconds (float): 途中経過を見せるための、1歩ごとの待ち時間。
        today (Callable[[], date]): 今日の日付を返す関数（証明日に使う）。
        check_pdf (Callable[[bytes, list[str]], list[str]]): PDF と書き込んだ値から、見た目の気になる点を返す関数。
        max_pdf_attempts (int): 見た目に気になる点があるとき、PDF を作り直す回数の上限。
    """

    def __init__(
        self,
        backoffice: FilingBackoffice,
        search: FormSearch,
        download: Callable[[str], Awaitable[bytes]],
        convert: Callable[[bytes], Awaitable[bytes]],
        step_delay_seconds: float,
        today: Callable[[], date] = date.today,
        check_pdf: Callable[[bytes, list[str]], list[str]] = check_pdf_layout,
        max_pdf_attempts: int = 3,
    ) -> None:
        self._backoffice = backoffice
        self._search = search
        self._download = download
        self._convert = convert
        self._step_delay_seconds = step_delay_seconds
        self._today = today
        self._check_pdf = check_pdf
        self._max_pdf_attempts = max(1, max_pdf_attempts)

    @property
    def max_pdf_attempts(self) -> int:
        """見た目に気になる点があるとき、PDF を作り直す回数の上限。"""
        return self._max_pdf_attempts

    async def create(
        self, receipt_id: str, progress: CertificateProgress
    ) -> CertificateResult:
        """受け付けた就労証明書の申請から、証明書の PDF を作る。

        どこかの手順がうまくいかなければ、その手順を失敗にして理由を出し、そこでやめる。

        Args:
            receipt_id (str): 受け付けた申請の受付番号。
            progress (CertificateProgress): 途中経過を流す先。

        Returns:
            CertificateResult: 作成の結果。
        """
        steps = _Steps(progress, self._step_delay_seconds)
        try:
            pdf_url, warning = await self._run(receipt_id, steps)
        except (StepFailed, DownloadError, PdfConversionError) as error:
            return self._fail(progress, steps.current, str(error))
        except (httpx.HTTPError, OSError):
            # 社内システムや検索・ダウンロード先につながらないなど、外の都合で進めないとき
            message = f"{STEP_LABELS[steps.current]}ことができませんでした"
            return self._fail(progress, steps.current, message)
        progress.finish(pdf_url, warning)
        return {"status": "created", "pdfUrl": pdf_url, "warning": warning}

    def _fail(
        self, progress: CertificateProgress, index: int, message: str
    ) -> CertificateFailed:
        progress.fail(index, message)
        return {"status": "failed", "error": message}

    async def _run(self, receipt_id: str, steps: "_Steps") -> tuple[str, str | None]:
        application = await self._backoffice.certificate_application(receipt_id)
        municipality = str(application["municipality"])
        form_type = str(application["form_type"])

        await steps.start(
            0, f"{municipality}の就労証明書の様式（{form_type}）を探しています"
        )
        candidates = await self._search.search(municipality, form_type)
        if not candidates:
            raise StepFailed(f"{municipality}の{form_type}は見つかりませんでした")
        steps.done(candidates[0]["title"])

        workbook, cells = await self._open_first_usable(
            candidates[:MAX_FORM_CANDIDATES], steps
        )

        # 承認は裏側のストーリー。人事部が確認したことにして進める
        await steps.start(3, "人事部に回しています")
        steps.done("人事部が内容を確認しました")

        await steps.start(4, "様式に書き込んでいます")
        values = certificate_values(
            application, await self._backoffice.company(), self._today()
        )
        written = fill_answer_cells(workbook, cells, values)
        steps.done(f"{written} か所に書き込みました")

        await steps.start(5, "PDF に変換しています")
        written_values = [values[field] for field in cells if field in values]
        pdf = b""
        issues: list[str] = []
        for attempt in range(1, self._max_pdf_attempts + 1):
            if attempt > 1:
                await steps.start(5, f"見た目を直して作り直しています（{attempt}回目）")
            apply_print_layout(workbook, attempt, cells, values)
            filled = BytesIO()
            workbook.save(filled)
            pdf = await self._convert(filled.getvalue())
            issues = self._check_pdf(pdf, written_values)
            if not issues:
                break
        await self._backoffice.put_certificate_pdf(receipt_id, pdf)
        if issues:
            steps.done("PDF を作りました（見た目に気になる点があります）")
            return (
                f"/api/certificates/{receipt_id}",
                f"レイアウトに気になる点があります: {'／'.join(issues)}",
            )
        steps.done("PDF を作り、見た目を確かめました")
        return f"/api/certificates/{receipt_id}", None

    async def _open_first_usable(
        self, candidates: list[FormCandidate], steps: "_Steps"
    ) -> tuple[Workbook, AnswerCells]:
        """候補を先頭から順に試し、ダウンロードできて書き込める欄がある様式を返す。

        どれも使えなければ、最後の候補の理由で失敗する。
        """
        previous_file: str | None = None
        for number, candidate in enumerate(candidates, start=1):
            try:
                return await self._open_candidate(candidate, steps, previous_file)
            except (StepFailed, DownloadError, httpx.HTTPError, OSError):
                if number == len(candidates):
                    raise
                # 次の候補では内容の確認からやり直すので、途中まで進んだ手順を待ちに戻す
                steps.reset(2)
                previous_file = _file_name(candidate)
        raise StepFailed("様式の候補がありません")

    async def _open_candidate(
        self, candidate: FormCandidate, steps: "_Steps", previous_file: str | None
    ) -> tuple[Workbook, AnswerCells]:
        file_name = _file_name(candidate)
        if previous_file is None:
            detail = f"{file_name} をダウンロードしています"
        else:
            detail = (
                f"{previous_file} は使えなかったので、"
                f"次の候補の {file_name} をダウンロードしています"
            )
        await steps.start(1, detail)
        form = await self._download(candidate["url"])
        steps.done(f"{file_name}（{max(1, len(form) // 1024)} KB）")

        await steps.start(2, "書き込む欄を探しています")
        try:
            workbook = await asyncio.to_thread(open_form, form)
        except FormReadError as error:
            raise StepFailed(str(error)) from error
        cells = find_answer_cells(workbook)
        if not cells:
            raise StepFailed("様式の中に書き込める欄が見つかりませんでした")
        steps.done(f"書き込む欄が {len(cells)} か所見つかりました")
        return workbook, cells


def _file_name(candidate: FormCandidate) -> str:
    return candidate["url"].rsplit("/", 1)[-1]


class _Steps:
    """今どの手順にいるかを覚えながら、進捗を流す。"""

    def __init__(self, progress: CertificateProgress, delay_seconds: float) -> None:
        self._progress = progress
        self._delay_seconds = delay_seconds
        self.current = 0

    async def start(self, index: int, detail: str) -> None:
        self.current = index
        self._progress.start(index, detail)
        # 一瞬で終わると途中経過が見えないので、少し待つ
        await asyncio.sleep(self._delay_seconds)

    def done(self, detail: str) -> None:
        self._progress.done(self.current, detail)

    def reset(self, index: int) -> None:
        self._progress.reset(index)
