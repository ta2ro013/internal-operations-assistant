from datetime import date
from io import BytesIO

import httpx
import pytest
from ag_ui.core import ActivitySnapshotEvent, BaseEvent
from openpyxl import Workbook, load_workbook

from agent.backoffice import Company
from agent.filing.download import DownloadError
from agent.filing.filer import CertificateFiler
from agent.filing.pdf import PdfConversionError
from agent.filing.progress import CertificateProgress
from agent.filing.search import FormCandidate

APPLICATION: dict[str, str | int | None] = {
    "name": "山田 花子",
    "department": "総務部",
    "hire_date": "2023-04-01",
    "purpose": "保育所の入所申込",
    "purpose_detail": None,
    "municipality": "横浜市",
    "form_type": "自治体共通の様式",
}
CANDIDATE: FormCandidate = {
    "title": "横浜市 就労証明書（自治体共通の様式）",
    "url": "http://municipality:8000/forms/yokohama-common.xlsx",
}


def make_form(headings: list[str]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    for row, heading in enumerate(headings, start=1):
        sheet.cell(row=row, column=1, value=heading)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


class FakeBackoffice:
    def __init__(self) -> None:
        self.pdfs: dict[str, bytes] = {}

    async def certificate_application(
        self, receipt_id: str
    ) -> dict[str, str | int | None]:
        return APPLICATION

    async def company(self) -> Company:
        return {
            "name": "株式会社サンプル",
            "address": "神奈川県横浜市西区みなとみらい1-1-1",
            "representative": "代表取締役 佐藤 一郎",
            "phone": "045-000-0000",
        }

    async def put_certificate_pdf(self, receipt_id: str, pdf: bytes) -> None:
        self.pdfs[receipt_id] = pdf


class FakeSearch:
    def __init__(self, candidates: list[FormCandidate]) -> None:
        self.candidates = candidates

    async def search(self, municipality: str, form_type: str) -> list[FormCandidate]:
        return self.candidates


class Recorder:
    """ダウンロードと変換の偽物。受け取ったものを覚えておく。"""

    def __init__(
        self,
        form: bytes = make_form(["氏名", "入社日", "証明日"]),
        download_error: str | None = None,
        convert_error: str | None = None,
        forms_by_url: dict[str, bytes | DownloadError] | None = None,
    ) -> None:
        self.form = form
        self.forms_by_url = forms_by_url or {}
        self.download_error = download_error
        self.convert_error = convert_error
        self.downloaded: list[str] = []
        self.converted: list[bytes] = []

    async def download(self, url: str) -> bytes:
        self.downloaded.append(url)
        if self.download_error is not None:
            raise DownloadError(self.download_error)
        form = self.forms_by_url.get(url, self.form)
        if isinstance(form, DownloadError):
            raise form
        return form

    async def convert(self, xlsx: bytes) -> bytes:
        self.converted.append(xlsx)
        if self.convert_error is not None:
            raise PdfConversionError(self.convert_error)
        return b"%PDF-1.7 certificate"


class FakeCheck:
    """PDF のチェックの偽物。回ごとに返す気になる点を決めておき、受け取った値を覚える。"""

    def __init__(self, issues_per_attempt: list[list[str]] | None = None) -> None:
        self.issues_per_attempt = issues_per_attempt or []
        self.expected_values: list[list[str]] = []

    def __call__(self, pdf: bytes, expected_values: list[str]) -> list[str]:
        attempt = len(self.expected_values)
        self.expected_values.append(expected_values)
        if attempt < len(self.issues_per_attempt):
            return self.issues_per_attempt[attempt]
        return []


def make_filer(
    backoffice: FakeBackoffice,
    recorder: Recorder,
    candidates: list[FormCandidate] | None = None,
    check: FakeCheck | None = None,
    max_attempts: int = 3,
) -> CertificateFiler:
    return CertificateFiler(
        backoffice=backoffice,
        search=FakeSearch([CANDIDATE] if candidates is None else candidates),
        download=recorder.download,
        convert=recorder.convert,
        step_delay_seconds=0,
        today=lambda: date(2026, 11, 25),
        check_pdf=check or FakeCheck(),
        max_pdf_attempts=max_attempts,
    )


async def run(filer: CertificateFiler) -> tuple[dict, list[ActivitySnapshotEvent]]:
    events: list[BaseEvent] = []
    result = await filer.create("receipt-1", CertificateProgress(events.append))
    snapshots = [event for event in events if isinstance(event, ActivitySnapshotEvent)]
    return dict(result), snapshots


def step(snapshot: ActivitySnapshotEvent, index: int) -> dict:
    return snapshot.content["steps"][index]


@pytest.mark.anyio
async def test_create_fills_form_converts_and_stores_pdf() -> None:
    """様式が見つかったとき、書き込んだ様式を PDF にして社内システムに置き、PDF の URL を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    backoffice = FakeBackoffice()
    recorder = Recorder()

    # ---------------------
    # Act
    # ---------------------
    result, snapshots = await run(make_filer(backoffice, recorder))

    # ---------------------
    # Assert
    # ---------------------
    assert result == {
        "status": "created",
        "pdfUrl": "/api/certificates/receipt-1",
        "warning": None,
    }
    assert backoffice.pdfs == {"receipt-1": b"%PDF-1.7 certificate"}
    filled = load_workbook(BytesIO(recorder.converted[0])).active
    assert filled is not None
    assert [filled["B1"].value, filled["B2"].value, filled["B3"].value] == [
        "山田 花子",
        "2023年4月1日",
        "2026年11月25日",
    ]
    assert snapshots[-1].content["pdfUrl"] == "/api/certificates/receipt-1"


@pytest.mark.anyio
async def test_create_reports_what_each_step_found() -> None:
    """様式が見つかったとき、見つけた様式・書き込む欄の数を手順の様子として流すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    filer = make_filer(FakeBackoffice(), Recorder())

    # ---------------------
    # Act
    # ---------------------
    _, snapshots = await run(filer)

    # ---------------------
    # Assert
    # ---------------------
    details = [step(snapshots[-2], index)["detail"] for index in range(6)]
    assert details[0] == "横浜市 就労証明書（自治体共通の様式）"
    assert details[2] == "書き込む欄が 3 か所見つかりました"
    assert details[4] == "3 か所に書き込みました"


@pytest.mark.anyio
async def test_create_fails_search_step_when_no_form_found() -> None:
    """様式が見つからないとき、「様式を探す」を失敗にして理由を出し、ダウンロードしないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    recorder = Recorder()
    filer = make_filer(FakeBackoffice(), recorder, candidates=[])

    # ---------------------
    # Act
    # ---------------------
    result, snapshots = await run(filer)

    # ---------------------
    # Assert
    # ---------------------
    message = "横浜市の自治体共通の様式は見つかりませんでした"
    assert result == {"status": "failed", "error": message}
    assert step(snapshots[-1], 0)["status"] == "failed"
    assert snapshots[-1].content["error"] == message
    assert recorder.downloaded == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("recorder", "failed_step", "message"),
    [
        (
            Recorder(download_error="様式が Excel（.xlsx）ではありません"),
            1,
            "様式が Excel（.xlsx）ではありません",
        ),
        (
            Recorder(form=make_form(["備考"])),
            2,
            "様式の中に書き込める欄が見つかりませんでした",
        ),
        (
            Recorder(convert_error="PDF に変換できませんでした"),
            5,
            "PDF に変換できませんでした",
        ),
    ],
)
async def test_create_fails_step_that_went_wrong(
    recorder: Recorder, failed_step: int, message: str
) -> None:
    """途中の手順がうまくいかないとき、その手順を失敗にして理由を出し、PDF を置かないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    backoffice = FakeBackoffice()
    filer = make_filer(backoffice, recorder)

    # ---------------------
    # Act
    # ---------------------
    result, snapshots = await run(filer)

    # ---------------------
    # Assert
    # ---------------------
    assert result == {"status": "failed", "error": message}
    assert step(snapshots[-1], failed_step)["status"] == "failed"
    assert backoffice.pdfs == {}


def candidate(name: str) -> FormCandidate:
    return {
        "title": f"様式 {name}",
        "url": f"https://www.city.example.lg.jp/{name}.xlsx",
    }


@pytest.mark.anyio
@pytest.mark.parametrize(
    "first_form",
    [DownloadError("ダウンロードできませんでした（404）"), make_form(["備考"])],
)
async def test_create_tries_next_candidate_when_first_is_unusable(
    first_form: bytes | DownloadError,
) -> None:
    """先頭の候補がダウンロードできない・書き込める欄がないとき、次の候補で証明書を作ること"""
    # ---------------------
    # Arrange
    # ---------------------
    first, second = candidate("first"), candidate("second")
    recorder = Recorder(forms_by_url={first["url"]: first_form})
    backoffice = FakeBackoffice()
    filer = make_filer(backoffice, recorder, candidates=[first, second])

    # ---------------------
    # Act
    # ---------------------
    result, _ = await run(filer)

    # ---------------------
    # Assert
    # ---------------------
    assert result["status"] == "created"
    assert recorder.downloaded == [first["url"], second["url"]]
    assert "receipt-1" in backoffice.pdfs


@pytest.mark.anyio
async def test_create_fails_with_last_reason_after_trying_three_candidates() -> None:
    """どの候補も使えないとき、先頭から3件だけ試し、最後の候補の理由で失敗し、内容の確認を待ちに戻すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    candidates = [candidate(name) for name in ("a", "b", "c", "d")]
    recorder = Recorder(
        forms_by_url={
            candidates[0]["url"]: make_form(["備考"]),
            candidates[1]["url"]: make_form(["備考"]),
            candidates[2]["url"]: DownloadError("ダウンロードできませんでした（404）"),
        }
    )
    filer = make_filer(FakeBackoffice(), recorder, candidates=candidates)

    # ---------------------
    # Act
    # ---------------------
    result, snapshots = await run(filer)

    # ---------------------
    # Assert
    # ---------------------
    assert result == {
        "status": "failed",
        "error": "ダウンロードできませんでした（404）",
    }
    assert recorder.downloaded == [c["url"] for c in candidates[:3]]
    assert step(snapshots[-1], 1)["status"] == "failed"
    assert step(snapshots[-1], 2)["status"] == "pending"


@pytest.mark.anyio
async def test_create_tells_that_next_candidate_is_being_tried() -> None:
    """次の候補を試すとき、ダウンロードの手順に、次の候補を試していることを出すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    first, second = candidate("first"), candidate("second")
    recorder = Recorder(forms_by_url={first["url"]: DownloadError("だめ")})
    filer = make_filer(FakeBackoffice(), recorder, candidates=[first, second])

    # ---------------------
    # Act
    # ---------------------
    _, snapshots = await run(filer)

    # ---------------------
    # Assert
    # ---------------------
    details = [step(snapshot, 1)["detail"] for snapshot in snapshots]
    assert any(
        "first.xlsx は使えなかったので、次の候補の second.xlsx をダウンロードしています"
        == detail
        for detail in details
    )


class UnreachableSearch:
    async def search(self, municipality: str, form_type: str) -> list[FormCandidate]:
        raise httpx.ConnectError("つながりません")


@pytest.mark.anyio
async def test_create_fails_step_when_server_is_unreachable() -> None:
    """検索のサーバーにつながらないとき、「様式を探す」を失敗にして理由を出すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    recorder = Recorder()
    filer = CertificateFiler(
        backoffice=FakeBackoffice(),
        search=UnreachableSearch(),
        download=recorder.download,
        convert=recorder.convert,
        step_delay_seconds=0,
    )

    # ---------------------
    # Act
    # ---------------------
    result, snapshots = await run(filer)

    # ---------------------
    # Assert
    # ---------------------
    assert result == {"status": "failed", "error": "様式を探すことができませんでした"}
    assert step(snapshots[-1], 0)["status"] == "failed"


@pytest.mark.anyio
async def test_create_converts_form_fitted_to_one_page_width() -> None:
    """PDF にするとき、様式を横1ページに収める設定にしてから渡すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    recorder = Recorder()

    # ---------------------
    # Act
    # ---------------------
    await run(make_filer(FakeBackoffice(), recorder))

    # ---------------------
    # Assert
    # ---------------------
    sheet = load_workbook(BytesIO(recorder.converted[0])).active
    assert sheet is not None
    assert sheet.page_setup.fitToWidth == 1


@pytest.mark.anyio
async def test_pdf_is_checked_with_written_values() -> None:
    """PDF にしたとき、様式に書き込んだ値を渡して見た目を確かめること"""
    # ---------------------
    # Arrange
    # ---------------------
    check = FakeCheck()

    # ---------------------
    # Act
    # ---------------------
    await run(make_filer(FakeBackoffice(), Recorder(), check=check))

    # ---------------------
    # Assert
    # ---------------------
    assert check.expected_values == [["山田 花子", "2023年4月1日", "2026年11月25日"]]


@pytest.mark.anyio
async def test_pdf_is_rebuilt_with_stronger_layout_until_it_passes() -> None:
    """1回目の PDF に気になる点があるとき、印刷の設定を強めて作り直し、2回目で通れば注意を出さないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    recorder = Recorder()
    check = FakeCheck([["PDF が 2 ページに分かれています"]])

    # ---------------------
    # Act
    # ---------------------
    result, snapshots = await run(make_filer(FakeBackoffice(), recorder, check=check))

    # ---------------------
    # Assert
    # ---------------------
    assert len(recorder.converted) == 2
    second = load_workbook(BytesIO(recorder.converted[1])).active
    assert second is not None
    assert second.page_setup.orientation == "landscape"
    assert result["warning"] is None
    assert snapshots[-1].content["warning"] is None


@pytest.mark.anyio
@pytest.mark.parametrize("max_attempts", [1, 3])
async def test_pdf_is_returned_with_warning_after_all_attempts(
    max_attempts: int,
) -> None:
    """決めた回数作り直しても気になる点が残るとき、最後の PDF を置き、注意を出すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    backoffice = FakeBackoffice()
    recorder = Recorder()
    check = FakeCheck([["PDF が 2 ページに分かれています"]] * max_attempts)

    # ---------------------
    # Act
    # ---------------------
    result, snapshots = await run(
        make_filer(backoffice, recorder, check=check, max_attempts=max_attempts)
    )

    # ---------------------
    # Assert
    # ---------------------
    warning = "レイアウトに気になる点があります: PDF が 2 ページに分かれています"
    assert len(recorder.converted) == max_attempts
    assert result == {
        "status": "created",
        "pdfUrl": "/api/certificates/receipt-1",
        "warning": warning,
    }
    assert snapshots[-1].content["warning"] == warning
    assert backoffice.pdfs == {"receipt-1": b"%PDF-1.7 certificate"}
