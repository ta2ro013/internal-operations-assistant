import httpx
import pytest

from agent.filing.download import (
    DownloadError,
    PrefixUrlPolicy,
    PublicHttpsUrlPolicy,
    download_form,
)

XLSX = b"PK\x03\x04" + b"0" * 100

requested_urls: list[str] = []
requests: list[httpx.Request] = []


def fake_web(request: httpx.Request) -> httpx.Response:
    requested_urls.append(str(request.url))
    requests.append(request)
    if request.url.path.endswith("large.xlsx"):
        return httpx.Response(200, content=XLSX + b"0" * 2000)
    if request.url.path.endswith("page.xlsx"):
        return httpx.Response(200, content=b"<html>not excel</html>")
    return httpx.Response(200, content=XLSX)


def make_http() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(fake_web))


def resolver_for(address: str):
    async def resolve(host: str) -> list[str]:
        return [address]

    return resolve


@pytest.mark.anyio
async def test_download_returns_excel_bytes() -> None:
    """許された URL の Excel をダウンロードしたとき、その中身を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    policy = PrefixUrlPolicy("http://municipality:8000/")

    # ---------------------
    # Act
    # ---------------------
    data = await download_form(
        "http://municipality:8000/forms/yokohama-common.xlsx", make_http(), policy
    )

    # ---------------------
    # Assert
    # ---------------------
    assert data == XLSX


@pytest.mark.anyio
async def test_download_rejects_url_outside_policy_without_request() -> None:
    """許されていない URL のとき、取りに行かずに DownloadError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    requested_urls.clear()
    policy = PrefixUrlPolicy("http://municipality:8000/")

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(DownloadError):
        await download_form("http://backoffice:8000/company.xlsx", make_http(), policy)
    assert requested_urls == []


@pytest.mark.anyio
async def test_download_rejects_too_large_file() -> None:
    """上限より大きいファイルのとき、DownloadError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    policy = PrefixUrlPolicy("http://municipality:8000/")

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(DownloadError, match="大きすぎ"):
        await download_form(
            "http://municipality:8000/forms/large.xlsx",
            make_http(),
            policy,
            max_bytes=1000,
        )


@pytest.mark.anyio
async def test_download_rejects_non_excel_content() -> None:
    """中身が Excel（.xlsx）でないとき、DownloadError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    policy = PrefixUrlPolicy("http://municipality:8000/")

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(DownloadError, match="Excel"):
        await download_form(
            "http://municipality:8000/forms/page.xlsx", make_http(), policy
        )


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("url", "address"),
    [
        ("http://www.city.yokohama.lg.jp/files/shuro.xlsx", "93.184.216.34"),
        ("https://www.city.yokohama.lg.jp:8443/files/shuro.xlsx", "93.184.216.34"),
        ("https://www.example.com/files/shuro.xlsx", "93.184.216.34"),
        ("https://evillg.jp/files/shuro.xlsx", "93.184.216.34"),
        ("https://internal.lg.jp/shuro.xlsx", "10.0.0.5"),
        ("https://localhost.lg.jp/shuro.xlsx", "127.0.0.1"),
        ("https://metadata.lg.jp/shuro.xlsx", "169.254.169.254"),
    ],
)
async def test_public_policy_rejects_unsafe_url(url: str, address: str) -> None:
    """Web の URL が https でない・443 以外のポート・探すドメインの外・行き先が内側のアドレスのとき、DownloadError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    policy = PublicHttpsUrlPolicy(["lg.jp"], resolve=resolver_for(address))

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(DownloadError):
        await policy.check(url)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "url",
    [
        "https://www.city.yokohama.lg.jp/files/shuro.xlsx",
        "https://www.city.yokohama.lg.jp:443/files/shuro.xlsx",
        "https://lg.jp/files/shuro.xlsx",
    ],
)
async def test_public_policy_returns_checked_address(url: str) -> None:
    """探すドメインの下の https の URL で、行き先が外のアドレスのとき、確かめたアドレスを返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    policy = PublicHttpsUrlPolicy(["lg.jp"], resolve=resolver_for("93.184.216.34"))

    # ---------------------
    # Act
    # ---------------------
    address = await policy.check(url)

    # ---------------------
    # Assert
    # ---------------------
    assert address == "93.184.216.34"


@pytest.mark.anyio
async def test_download_connects_to_checked_address_with_original_host() -> None:
    """決まりが確かめたアドレスを返したとき、そのアドレスにつなぎ、Host と証明書の確認には元のホスト名を使うこと"""
    # ---------------------
    # Arrange
    # ---------------------
    requests.clear()
    policy = PublicHttpsUrlPolicy(["lg.jp"], resolve=resolver_for("93.184.216.34"))

    # ---------------------
    # Act
    # ---------------------
    await download_form(
        "https://www.city.yokohama.lg.jp/files/shuro.xlsx?v=1", make_http(), policy
    )

    # ---------------------
    # Assert
    # ---------------------
    [request] = requests
    assert str(request.url) == "https://93.184.216.34/files/shuro.xlsx?v=1"
    assert request.headers["host"] == "www.city.yokohama.lg.jp"
    assert request.extensions["sni_hostname"] == "www.city.yokohama.lg.jp"


@pytest.mark.anyio
async def test_download_brackets_checked_ipv6_address() -> None:
    """確かめたアドレスが IPv6 のとき、角かっこで囲んだアドレスにつなぐこと"""
    # ---------------------
    # Arrange
    # ---------------------
    requests.clear()
    policy = PublicHttpsUrlPolicy(
        ["lg.jp"], resolve=resolver_for("2606:2800:220:1:248:1893:25c8:1946")
    )

    # ---------------------
    # Act
    # ---------------------
    await download_form(
        "https://www.city.yokohama.lg.jp/files/shuro.xlsx", make_http(), policy
    )

    # ---------------------
    # Assert
    # ---------------------
    [request] = requests
    assert request.url.host == "2606:2800:220:1:248:1893:25c8:1946"
    assert request.headers["host"] == "www.city.yokohama.lg.jp"
