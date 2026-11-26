from collections.abc import Mapping

import httpx

from agent.backoffice import Backoffice
from agent.filing.download import (
    PrefixUrlPolicy,
    PublicHttpsUrlPolicy,
    UrlPolicy,
    download_form,
)
from agent.filing.filer import CertificateFiler
from agent.filing.pdf import convert_to_pdf
from agent.filing.search import BraveFormSearch, DummyFormSearch, FormSearch

DEFAULT_SITES = "lg.jp,go.jp"


def _municipality_url(env: Mapping[str, str]) -> str:
    if "MUNICIPALITY_URL" not in env:
        raise ValueError("MUNICIPALITY_URL を設定してください")
    return env["MUNICIPALITY_URL"].rstrip("/")


def _search_mode(env: Mapping[str, str]) -> str:
    mode = env.get("FORM_SEARCH", "dummy")
    if mode not in ("dummy", "brave"):
        raise ValueError(f"FORM_SEARCH は dummy か brave にしてください: {mode}")
    return mode


def _search_sites(env: Mapping[str, str]) -> list[str]:
    sites = env.get("FORM_SEARCH_SITES", DEFAULT_SITES).split(",")
    return [site.strip() for site in sites if site.strip()]


def create_form_search(env: Mapping[str, str], http: httpx.AsyncClient) -> FormSearch:
    """環境変数 FORM_SEARCH に合わせて、様式を探すものを作る。

    Args:
        env (Mapping[str, str]): 環境変数。
        http (httpx.AsyncClient): 使う HTTP クライアント。

    Returns:
        FormSearch: dummy ならダミーの自治体サイト、brave なら Brave Search API で探すもの。

    Raises:
        ValueError: 必要な環境変数がない、または FORM_SEARCH が知らない値のとき。
    """
    if _search_mode(env) == "brave":
        if not env.get("BRAVE_SEARCH_API_KEY"):
            raise ValueError(
                "FORM_SEARCH=brave のときは BRAVE_SEARCH_API_KEY を設定してください"
            )
        return BraveFormSearch(env["BRAVE_SEARCH_API_KEY"], _search_sites(env), http)
    return DummyFormSearch(_municipality_url(env), http)


def create_url_policy(env: Mapping[str, str]) -> UrlPolicy:
    """環境変数 FORM_SEARCH に合わせて、ダウンロードしてよい URL の決まりを作る。

    Args:
        env (Mapping[str, str]): 環境変数。

    Returns:
        UrlPolicy: dummy ならダミーの自治体サイトの下だけ、brave なら探すドメインの下の、外の https だけを許すもの。
    """
    if _search_mode(env) == "brave":
        return PublicHttpsUrlPolicy(_search_sites(env))
    return PrefixUrlPolicy(f"{_municipality_url(env)}/")


def create_filer(env: Mapping[str, str], backoffice: Backoffice) -> CertificateFiler:
    """環境変数から、申請エージェントを組み立てる。

    Args:
        env (Mapping[str, str]): 環境変数。
        backoffice (Backoffice): 社内システム。

    Returns:
        CertificateFiler: 申請エージェント。
    """
    http = httpx.AsyncClient(timeout=30)
    policy = create_url_policy(env)

    async def download(url: str) -> bytes:
        return await download_form(url, http, policy)

    return CertificateFiler(
        backoffice=backoffice,
        search=create_form_search(env, http),
        download=download,
        convert=convert_to_pdf,
        step_delay_seconds=float(env.get("FILING_STEP_DELAY_SECONDS", "1")),
        max_pdf_attempts=int(env.get("FILING_PDF_MAX_ATTEMPTS", "3")),
    )
