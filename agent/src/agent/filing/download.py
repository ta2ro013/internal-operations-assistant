import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable
from typing import Protocol
from urllib.parse import urlsplit, urlunsplit

import httpx

MAX_FORM_BYTES = 5 * 1024 * 1024
XLSX_SIGNATURE = b"PK\x03\x04"


class DownloadError(Exception):
    """様式をダウンロードできなかった。メッセージはそのまま進捗カードに出す。"""


class UrlPolicy(Protocol):
    """ダウンロードしてよい URL かを確かめる。"""

    async def check(self, url: str) -> str | None:
        """許されない URL なら DownloadError を投げる。

        Returns:
            str | None: つなぐ先として確かめた IP アドレス。決めていなければ None（URL のホストにそのままつなぐ）。
        """
        ...


class PrefixUrlPolicy:
    """決まった URL（ダミーの自治体サイト）の下だけを許す。

    Args:
        prefix (str): 許す URL の始まり。
    """

    def __init__(self, prefix: str) -> None:
        self._prefix = prefix

    async def check(self, url: str) -> None:
        """URL が prefix で始まらなければ DownloadError を投げる。"""
        if not url.startswith(self._prefix):
            raise DownloadError("この URL からはダウンロードできません")


Resolver = Callable[[str], Awaitable[list[str]]]


async def resolve_host(host: str) -> list[str]:
    """ホスト名の IP アドレスを引く。"""
    infos = await asyncio.get_running_loop().getaddrinfo(
        host, None, type=socket.SOCK_STREAM
    )
    return [str(info[4][0]) for info in infos]


class PublicHttpsUrlPolicy:
    """Web 検索で見つけた URL のうち、探すドメインの下の https（443）で、行き先が外のアドレスのものだけを許す。

    LLM や検索結果が選んだ URL で、社内のコンテナ（backoffice など）を狙われないようにする。
    確かめたアドレスを返すので、ダウンロードはそのアドレスにつなぐ。名前を引き直すと、
    確かめたあとに内側のアドレスへ向け直される（DNS リバインディング）おそれがあるため。

    Args:
        sites (list[str]): 探すドメイン（「lg.jp」など）。この下のホストだけを許す。
        resolve (Resolver): ホスト名の IP アドレスを引く関数。テストで差し替える。
    """

    def __init__(self, sites: list[str], resolve: Resolver = resolve_host) -> None:
        self._sites = [site.lower() for site in sites]
        self._resolve = resolve

    async def check(self, url: str) -> str:
        """https でない・443 以外のポート・探すドメインの外・行き先が外のアドレスでない URL なら、
        DownloadError を投げる。許すときは、つなぐ先の IP アドレスを返す。"""
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            raise DownloadError("https の URL だけダウンロードできます")
        if parts.port not in (None, 443) or not self._is_in_sites(parts.hostname):
            raise DownloadError("この URL からはダウンロードできません")
        addresses = await self._resolve(parts.hostname)
        if not addresses or not all(
            ipaddress.ip_address(address).is_global for address in addresses
        ):
            raise DownloadError("この URL からはダウンロードできません")
        return addresses[0]

    def _is_in_sites(self, host: str) -> bool:
        return any(host == site or host.endswith(f".{site}") for site in self._sites)


async def download_form(
    url: str,
    http: httpx.AsyncClient,
    policy: UrlPolicy,
    max_bytes: int = MAX_FORM_BYTES,
) -> bytes:
    """様式の Excel をダウンロードする。

    リダイレクトはたどらない（たどると、許していない URL に行けてしまうため）。

    Args:
        url (str): 様式の URL。
        http (httpx.AsyncClient): 使う HTTP クライアント。
        policy (UrlPolicy): ダウンロードしてよい URL かを確かめるもの。
        max_bytes (int): 受け取る大きさの上限。

    Returns:
        bytes: Excel（.xlsx）の中身。

    Raises:
        DownloadError: 許されない URL・取れない・大きすぎる・Excel でないとき。
    """
    address = await policy.check(url)
    request_url, headers, extensions = url, {}, {}
    if address is not None:
        request_url, headers, extensions = _pinned_request(url, address)
    data = bytearray()
    async with http.stream(
        "GET",
        request_url,
        headers=headers,
        extensions=extensions,
        follow_redirects=False,
    ) as response:
        if response.status_code != httpx.codes.OK:
            raise DownloadError(
                f"ダウンロードできませんでした（{response.status_code}）"
            )
        async for chunk in response.aiter_bytes():
            data.extend(chunk)
            if len(data) > max_bytes:
                raise DownloadError("様式のファイルが大きすぎます")
    if not data.startswith(XLSX_SIGNATURE):
        raise DownloadError("様式が Excel（.xlsx）ではありません")
    return bytes(data)


def _pinned_request(
    url: str, address: str
) -> tuple[str, dict[str, str], dict[str, str]]:
    """確かめた IP アドレスにつなぐ要求の URL・ヘッダー・拡張を作る。

    Host ヘッダーと、TLS の SNI・証明書の確認には、元のホスト名を使う。
    """
    parts = urlsplit(url)
    host = parts.hostname or ""
    netloc = f"[{address}]" if ":" in address else address
    return (
        urlunsplit(parts._replace(netloc=netloc)),
        {"Host": host},
        {"sni_hostname": host},
    )
