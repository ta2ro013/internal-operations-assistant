import httpx
import pytest

from agent.backoffice import Backoffice
from agent.filing.config import create_filer, create_form_search, create_url_policy
from agent.filing.download import PrefixUrlPolicy, PublicHttpsUrlPolicy
from agent.filing.search import BraveFormSearch, DummyFormSearch

DUMMY_ENV = {"MUNICIPALITY_URL": "http://municipality:8000"}


def test_default_uses_dummy_search_and_municipality_site_only() -> None:
    """FORM_SEARCH がないとき、ダミーの検索を使い、ダウンロードはダミーの自治体サイトだけに限ること"""
    # ---------------------
    # Arrange
    # ---------------------
    env = DUMMY_ENV

    # ---------------------
    # Act
    # ---------------------
    search = create_form_search(env, httpx.AsyncClient())
    policy = create_url_policy(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(search, DummyFormSearch)
    assert isinstance(policy, PrefixUrlPolicy)


@pytest.mark.anyio
async def test_dummy_policy_rejects_url_outside_municipality_site() -> None:
    """ダミーの検索のとき、自治体サイトの外の URL はダウンロードさせないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    policy = create_url_policy(DUMMY_ENV)

    # ---------------------
    # Act・Assert
    # ---------------------
    await policy.check("http://municipality:8000/forms/yokohama-common.xlsx")
    with pytest.raises(Exception, match="ダウンロードできません"):
        await policy.check("http://municipality:8000.evil.example/x.xlsx")


@pytest.mark.anyio
async def test_brave_policy_rejects_url_outside_search_sites() -> None:
    """本物の検索のとき、FORM_SEARCH_SITES の外のドメインの URL はダウンロードさせないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    env = {
        "FORM_SEARCH": "brave",
        "BRAVE_SEARCH_API_KEY": "secret",
        "FORM_SEARCH_SITES": "lg.jp, go.jp",
    }
    policy = create_url_policy(env)

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(Exception, match="ダウンロードできません"):
        await policy.check("https://www.example.com/x.xlsx")


def test_brave_uses_brave_search_and_public_https_policy() -> None:
    """FORM_SEARCH が brave で API キーがあるとき、Brave の検索と、外の https だけ許す制限を使うこと"""
    # ---------------------
    # Arrange
    # ---------------------
    env = {"FORM_SEARCH": "brave", "BRAVE_SEARCH_API_KEY": "secret"}

    # ---------------------
    # Act
    # ---------------------
    search = create_form_search(env, httpx.AsyncClient())
    policy = create_url_policy(env)

    # ---------------------
    # Assert
    # ---------------------
    assert isinstance(search, BraveFormSearch)
    assert isinstance(policy, PublicHttpsUrlPolicy)


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({"FORM_SEARCH": "brave"}, "BRAVE_SEARCH_API_KEY"),
        ({"FORM_SEARCH": "google"}, "FORM_SEARCH"),
        ({}, "MUNICIPALITY_URL"),
    ],
)
def test_invalid_settings_raise_value_error(env: dict[str, str], message: str) -> None:
    """設定が足りない・知らない検索の方法のとき、どの環境変数かが分かる ValueError になること"""
    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(ValueError, match=message):
        create_form_search(env, httpx.AsyncClient())


@pytest.mark.parametrize(("env_value", "expected"), [(None, 3), ("5", 5)])
def test_filer_reads_pdf_max_attempts(env_value: str | None, expected: int) -> None:
    """FILING_PDF_MAX_ATTEMPTS があればその回数、なければ 3 回まで PDF を作り直すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    env = dict(DUMMY_ENV)
    if env_value is not None:
        env["FILING_PDF_MAX_ATTEMPTS"] = env_value

    # ---------------------
    # Act
    # ---------------------
    filer = create_filer(env, Backoffice("http://backoffice"))

    # ---------------------
    # Assert
    # ---------------------
    assert filer.max_pdf_attempts == expected
