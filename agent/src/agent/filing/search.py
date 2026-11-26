from typing import Protocol, TypedDict

import httpx

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"


class FormCandidate(TypedDict):
    """様式の検索で見つかった候補。

    Attributes:
        title (str): 表題。
        url (str): 様式（Excel）をダウンロードする URL。
    """

    title: str
    url: str


class FormSearch(Protocol):
    """自治体の就労証明書の様式を探す。"""

    async def search(self, municipality: str, form_type: str) -> list[FormCandidate]:
        """自治体と様式の種類から、様式の候補を探す。

        Args:
            municipality (str): 提出先の自治体。
            form_type (str): 様式の種類（自治体共通の様式か、自治体独自の様式か）。

        Returns:
            list[FormCandidate]: 見つかった様式の候補。よさそうな順。
        """
        ...


class DummyFormSearch:
    """ダミーの自治体サイトの窓口で、様式を探す。

    Args:
        base_url (str): ダミーの自治体サイトの URL。
        http (httpx.AsyncClient): 使う HTTP クライアント。
    """

    def __init__(self, base_url: str, http: httpx.AsyncClient) -> None:
        self._base_url = base_url.rstrip("/")
        self._http = http

    async def search(self, municipality: str, form_type: str) -> list[FormCandidate]:
        """ダミーの自治体サイトに問い合わせて、様式の候補を返す。"""
        response = await self._http.get(
            f"{self._base_url}/search",
            params={"q": f"{municipality} 就労証明書 {form_type}"},
        )
        response.raise_for_status()
        return [
            {"title": result["title"], "url": result["url"]}
            for result in response.json()
        ]


class BraveFormSearch:
    """Brave Search API（Web 検索）で、様式の Excel を探す。

    外に送るのは自治体の名前と様式の種類だけで、社員の個人情報は送らない。

    Args:
        api_key (str): Brave Search API のキー。
        sites (list[str]): 探すドメイン（「lg.jp」など）。
        http (httpx.AsyncClient): 使う HTTP クライアント。
    """

    def __init__(self, api_key: str, sites: list[str], http: httpx.AsyncClient) -> None:
        self._api_key = api_key
        self._sites = sites
        self._http = http

    async def search(self, municipality: str, form_type: str) -> list[FormCandidate]:
        """Brave に問い合わせて、Excel の URL だけを候補として返す。"""
        site_filter = " OR ".join(f"site:{site}" for site in self._sites)
        query = f"({site_filter}) {municipality} 就労証明書 {form_type} filetype:xlsx"
        response = await self._http.get(
            BRAVE_SEARCH_URL,
            params={"q": query},
            headers={
                "X-Subscription-Token": self._api_key,
                "Accept": "application/json",
            },
        )
        response.raise_for_status()
        results = response.json().get("web", {}).get("results", [])
        return [
            {"title": result["title"], "url": result["url"]}
            for result in results
            if result["url"].lower().endswith(".xlsx")
        ]
