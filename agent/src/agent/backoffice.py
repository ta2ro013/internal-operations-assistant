from collections.abc import Mapping
from typing import Any, Literal, NotRequired, TypedDict

import httpx


class ApplicationType(TypedDict):
    """社内システムの申請の種類。

    Attributes:
        id (str): 申請の種類の ID。
        name (str): 申請の名前。
        description (str): どんなときに使う申請か。
        path (str): 申請を受け付ける API のパス。
    """

    id: str
    name: str
    description: str
    path: str


class ApplicationReceipt(TypedDict):
    """申請 API が申請を受け付けた結果。

    Attributes:
        id (str): 受け付けた申請の ID（受付番号）。
        status (Literal["received"]): 申請の状態。
    """

    id: str
    status: Literal["received"]


class SubmissionError(TypedDict):
    """申請 API が返した、入力値の誤りの1件。

    Attributes:
        type (str): 誤りの種類（missing、less_than_equal など）。
        loc (list[str | int]): 誤りの場所。本文の項目なら ["body", 項目名]。
        msg (str): 誤りの内容（英語）。
        ctx (dict[str, object]): 誤りの種類ごとの補足（上限の値など）。種類によってはない。
    """

    type: str
    loc: list[str | int]
    msg: str
    ctx: NotRequired[dict[str, object]]


class InvalidApplication(TypedDict):
    """申請 API が入力値の誤りで申請を受け付けなかった結果。

    Attributes:
        status (Literal["invalid"]): 申請の状態。
        detail (list[SubmissionError]): 申請 API が返した誤りの一覧。
    """

    status: Literal["invalid"]
    detail: list[SubmissionError]


SubmitResult = ApplicationReceipt | InvalidApplication


class Company(TypedDict):
    """会社の情報。

    Attributes:
        name (str): 事業所名。
        address (str): 所在地。
        representative (str): 代表者名。
        phone (str): 電話番号。
    """

    name: str
    address: str
    representative: str
    phone: str


class Backoffice:
    """社内システム（ダミー）の API を呼ぶクライアント。

    Args:
        base_url (str): 社内システムの URL。
        http (httpx.AsyncClient | None): 使う HTTP クライアント。テストで差し替えるときに渡す。
    """

    def __init__(self, base_url: str, http: httpx.AsyncClient | None = None) -> None:
        self._http = http or httpx.AsyncClient(base_url=base_url)

    async def application_types(self) -> list[ApplicationType]:
        """申請の種類の一覧を取る。

        Returns:
            list[ApplicationType]: 申請の種類の一覧。
        """
        return await self._get("/application/types")

    async def openapi(self) -> dict[str, Any]:
        """社内システムの OpenAPI を取る。

        Returns:
            dict[str, Any]: OpenAPI の JSON。
        """
        return await self._get("/openapi.json")

    async def employee(self) -> dict[str, str]:
        """ログイン中の社員の情報を取る。

        Returns:
            dict[str, str]: 社員情報。項目名と値の組。
        """
        return await self._get("/employees/me")

    async def submit(self, path: str, values: Mapping[str, str | int]) -> SubmitResult:
        """申請 API に申請を送る。

        Args:
            path (str): 申請 API のパス。
            values (Mapping[str, str | int]): 申請の本文にする入力値。

        Returns:
            SubmitResult: 受け付けた結果。入力値に誤りがあれば status が invalid の結果。

        Raises:
            httpx.HTTPStatusError: 申請 API が 422 以外の失敗を返したとき。
        """
        response = await self._http.post(path, json=dict(values))
        if response.status_code == httpx.codes.UNPROCESSABLE_ENTITY:
            return {"status": "invalid", "detail": response.json()["detail"]}
        response.raise_for_status()
        return response.json()

    async def certificate_application(
        self, receipt_id: str
    ) -> dict[str, str | int | None]:
        """受け付けた就労証明書の申請を取る。

        Args:
            receipt_id (str): 受付番号。

        Returns:
            dict[str, str | int | None]: 申請の内容。項目名と値の組。
        """
        return await self._get(f"/application/certificate/{receipt_id}")

    async def company(self) -> Company:
        """会社の情報を取る。

        Returns:
            Company: 会社の情報。
        """
        return await self._get("/company")

    async def put_certificate_pdf(self, receipt_id: str, pdf: bytes) -> None:
        """作った就労証明書の PDF を社内システムに置く。

        Args:
            receipt_id (str): 受付番号。
            pdf (bytes): 就労証明書の PDF。
        """
        response = await self._http.put(
            f"/application/certificate/{receipt_id}/pdf",
            content=pdf,
            headers={"content-type": "application/pdf"},
        )
        response.raise_for_status()

    async def _get(self, path: str) -> Any:
        response = await self._http.get(path)
        response.raise_for_status()
        return response.json()
