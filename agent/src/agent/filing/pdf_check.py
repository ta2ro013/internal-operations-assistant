import re
from io import BytesIO

from pypdf import PdfReader


def _without_spaces(text: str) -> str:
    return re.sub(r"\s", "", text)


def read_pdf(pdf: bytes) -> tuple[str, int]:
    """PDF の文字とページ数を読む。

    Args:
        pdf (bytes): PDF の中身。

    Returns:
        tuple[str, int]: すべてのページの文字と、ページ数。
    """
    reader = PdfReader(BytesIO(pdf))
    text = "\n".join(page.extract_text() for page in reader.pages)
    return text, len(reader.pages)


def find_layout_issues(
    text: str, page_count: int, expected_values: list[str]
) -> list[str]:
    """PDF の見た目で気になる点を探す。

    Args:
        text (str): PDF の文字。
        page_count (int): PDF のページ数。
        expected_values (list[str]): 様式に書き込んだ値。

    Returns:
        list[str]: 気になる点。なければ空。
    """
    issues: list[str] = []
    if page_count > 1:
        issues.append(f"PDF が {page_count} ページに分かれています")
    # 文字を取り出すと空白の入り方が変わるので、空白を除いて比べる
    compact = _without_spaces(text)
    missing = [
        value for value in expected_values if _without_spaces(value) not in compact
    ]
    if missing:
        issues.append(f"PDF に入っていない値があります: {'、'.join(missing)}")
    if "###" in compact:
        issues.append("欄が狭くて表示しきれていない値があります（###）")
    return issues


def check_pdf_layout(pdf: bytes, expected_values: list[str]) -> list[str]:
    """PDF を読んで、見た目で気になる点を返す。

    Args:
        pdf (bytes): PDF の中身。
        expected_values (list[str]): 様式に書き込んだ値。

    Returns:
        list[str]: 気になる点。なければ空。
    """
    text, page_count = read_pdf(pdf)
    return find_layout_issues(text, page_count, expected_values)
