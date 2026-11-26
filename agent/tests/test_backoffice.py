import httpx
import pytest

from agent.backoffice import Backoffice

APPLICATION = {"name": "山田 花子", "municipality": "横浜市", "copies": 1}
COMPANY = {
    "name": "株式会社サンプル",
    "address": "神奈川県横浜市西区みなとみらい1-1-1",
    "representative": "代表取締役 佐藤 一郎",
    "phone": "045-000-0000",
}

# 偽の backoffice が受け取った PUT（パス、Content-Type、本文）
received_puts: list[tuple[str, str, bytes]] = []


def fake_backoffice(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if request.method == "GET" and path == "/application/certificate/receipt-1":
        return httpx.Response(200, json=APPLICATION)
    if request.method == "GET" and path == "/company":
        return httpx.Response(200, json=COMPANY)
    if request.method == "PUT" and path == "/application/certificate/receipt-1/pdf":
        received_puts.append((path, request.headers["content-type"], request.content))
        return httpx.Response(204)
    return httpx.Response(404)


def make_backoffice() -> Backoffice:
    http = httpx.AsyncClient(
        base_url="http://backoffice", transport=httpx.MockTransport(fake_backoffice)
    )
    return Backoffice("http://backoffice", http)


@pytest.mark.anyio
async def test_certificate_application_returns_application() -> None:
    """受付番号で就労証明書の申請を取ったとき、社内システムの申請の内容を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    backoffice = make_backoffice()

    # ---------------------
    # Act
    # ---------------------
    application = await backoffice.certificate_application("receipt-1")

    # ---------------------
    # Assert
    # ---------------------
    assert application == APPLICATION


@pytest.mark.anyio
async def test_certificate_application_with_unknown_id_raises() -> None:
    """知らない受付番号のとき、HTTPStatusError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    backoffice = make_backoffice()

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(httpx.HTTPStatusError):
        await backoffice.certificate_application("unknown")


@pytest.mark.anyio
async def test_company_returns_company() -> None:
    """会社の情報を取ったとき、社内システムの会社の情報を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    backoffice = make_backoffice()

    # ---------------------
    # Act
    # ---------------------
    company = await backoffice.company()

    # ---------------------
    # Assert
    # ---------------------
    assert company == COMPANY


@pytest.mark.anyio
async def test_put_certificate_pdf_sends_pdf() -> None:
    """就労証明書の PDF を置いたとき、application/pdf で本文に PDF を入れて送ること"""
    # ---------------------
    # Arrange
    # ---------------------
    backoffice = make_backoffice()
    received_puts.clear()

    # ---------------------
    # Act
    # ---------------------
    await backoffice.put_certificate_pdf("receipt-1", b"%PDF-1.7")

    # ---------------------
    # Assert
    # ---------------------
    assert received_puts == [
        ("/application/certificate/receipt-1/pdf", "application/pdf", b"%PDF-1.7")
    ]
