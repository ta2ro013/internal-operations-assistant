from io import BytesIO

import pytest
from pypdf import PdfWriter

from agent.filing.pdf_check import find_layout_issues, read_pdf

VALUES = ["山田 花子", "2023年4月1日"]


def test_no_issues_when_one_page_has_all_values() -> None:
    """1ページで、書き込んだ値が全部入っているとき、気になる点がないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    text = "氏名 山田 花子\n入社日 2023年4月1日"

    # ---------------------
    # Act
    # ---------------------
    issues = find_layout_issues(text, page_count=1, expected_values=VALUES)

    # ---------------------
    # Assert
    # ---------------------
    assert issues == []


@pytest.mark.parametrize(
    ("text", "page_count", "expected"),
    [
        (
            "氏名 山田 花子\n入社日 2023年4月1日",
            2,
            "PDF が 2 ページに分かれています",
        ),
        ("氏名 山田 花子\n入社日", 1, "PDF に入っていない値があります: 2023年4月1日"),
        (
            "氏名 山田 花子\n入社日 ###\n2023年4月1日",
            1,
            "欄が狭くて表示しきれていない値があります（###）",
        ),
    ],
)
def test_reports_layout_issue(text: str, page_count: int, expected: str) -> None:
    """ページが分かれている・値が入っていない・「###」があるとき、その気になる点を返すこと"""
    # ---------------------
    # Act
    # ---------------------
    issues = find_layout_issues(text, page_count, VALUES)

    # ---------------------
    # Assert
    # ---------------------
    assert issues == [expected]


def test_values_are_found_even_when_spaces_differ() -> None:
    """PDF の文字の空白が値と違うとき（「山田花子」など）も、値が入っているとみなすこと"""
    # ---------------------
    # Arrange
    # ---------------------
    text = "氏名山田　花子 入社日 2023年 4月1日"

    # ---------------------
    # Act
    # ---------------------
    issues = find_layout_issues(text, page_count=1, expected_values=VALUES)

    # ---------------------
    # Assert
    # ---------------------
    assert issues == []


def test_read_pdf_returns_page_count() -> None:
    """PDF を読んだとき、ページ数を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    writer.add_blank_page(width=595, height=842)
    output = BytesIO()
    writer.write(output)

    # ---------------------
    # Act
    # ---------------------
    _, page_count = read_pdf(output.getvalue())

    # ---------------------
    # Assert
    # ---------------------
    assert page_count == 2
