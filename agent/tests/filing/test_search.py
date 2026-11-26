import httpx
import pytest

from agent.filing.search import BraveFormSearch, DummyFormSearch

# 偽のサーバーが受け取った問い合わせ
received: list[httpx.Request] = []


def fake_municipality(request: httpx.Request) -> httpx.Response:
    received.append(request)
    return httpx.Response(
        200,
        json=[
            {
                "title": "横浜市 就労証明書（自治体共通の様式）",
                "url": "http://municipality:8000/forms/yokohama-common.xlsx",
                "municipality": "横浜市",
                "form_type": "自治体共通の様式",
            }
        ],
    )


def fake_brave(request: httpx.Request) -> httpx.Response:
    received.append(request)
    return httpx.Response(
        200,
        json={
            "web": {
                "results": [
                    {
                        "title": "就労証明書について",
                        "url": "https://www.city.yokohama.lg.jp/kosodate/shuro.html",
                    },
                    {
                        "title": "就労証明書（Excel）",
                        "url": "https://www.city.yokohama.lg.jp/files/shuro.xlsx",
                    },
                ]
            }
        },
    )


def client_for(handler: httpx.MockTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=handler)


@pytest.mark.anyio
async def test_dummy_search_asks_municipality_site() -> None:
    """ダミーの検索で探したとき、自治体サイトに市と様式の種類で問い合わせ、表題と URL を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    received.clear()
    search = DummyFormSearch(
        "http://municipality:8000", client_for(httpx.MockTransport(fake_municipality))
    )

    # ---------------------
    # Act
    # ---------------------
    candidates = await search.search("横浜市", "自治体共通の様式")

    # ---------------------
    # Assert
    # ---------------------
    assert received[0].url.path == "/search"
    assert received[0].url.params["q"] == "横浜市 就労証明書 自治体共通の様式"
    assert candidates == [
        {
            "title": "横浜市 就労証明書（自治体共通の様式）",
            "url": "http://municipality:8000/forms/yokohama-common.xlsx",
        }
    ]


@pytest.mark.anyio
async def test_brave_search_sends_key_and_site_filtered_query() -> None:
    """Brave で探したとき、API キーをヘッダーで送り、探すドメインと Excel に絞った言葉で問い合わせること"""
    # ---------------------
    # Arrange
    # ---------------------
    received.clear()
    search = BraveFormSearch(
        "secret-key", ["lg.jp", "go.jp"], client_for(httpx.MockTransport(fake_brave))
    )

    # ---------------------
    # Act
    # ---------------------
    await search.search("横浜市", "自治体共通の様式")

    # ---------------------
    # Assert
    # ---------------------
    request = received[0]
    assert str(request.url).startswith("https://api.search.brave.com/res/v1/web/search")
    assert request.headers["x-subscription-token"] == "secret-key"
    assert request.url.params["q"] == (
        "(site:lg.jp OR site:go.jp) 横浜市 就労証明書 自治体共通の様式 filetype:xlsx"
    )


@pytest.mark.anyio
async def test_brave_search_returns_only_excel_results() -> None:
    """Brave の結果に Excel でないページが混じっているとき、Excel の URL だけを返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    search = BraveFormSearch(
        "secret-key", ["lg.jp"], client_for(httpx.MockTransport(fake_brave))
    )

    # ---------------------
    # Act
    # ---------------------
    candidates = await search.search("横浜市", "自治体共通の様式")

    # ---------------------
    # Assert
    # ---------------------
    assert candidates == [
        {
            "title": "就労証明書（Excel）",
            "url": "https://www.city.yokohama.lg.jp/files/shuro.xlsx",
        }
    ]
