from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from municipality.app import create_app


def make_client() -> TestClient:
    return TestClient(create_app())


@pytest.mark.parametrize(
    ("query", "expected_files"),
    [
        ("横浜市 就労証明書 自治体共通の様式", ["yokohama-common.xlsx"]),
        ("神奈川県横浜市 就労証明書 自治体独自の様式", ["yokohama-own.xlsx"]),
        ("横浜 就労証明書", ["yokohama-common.xlsx", "yokohama-own.xlsx"]),
        ("川崎市 就労証明書 自治体共通の様式", ["kawasaki-common.xlsx"]),
        ("川崎市 就労証明書 自治体独自の様式", []),
        ("札幌市 就労証明書", []),
    ],
)
def test_search_returns_forms_for_municipality_and_form_type(
    query: str, expected_files: list[str]
) -> None:
    """市の名前と様式の種類で探したとき、当てはまる様式だけを返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/search", params={"q": query})

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert [result["url"].rsplit("/", 1)[-1] for result in response.json()] == (
        expected_files
    )


def test_search_result_has_title_and_absolute_url() -> None:
    """様式が見つかったとき、表題・ダウンロードできる URL・市・様式の種類を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/search", params={"q": "横浜市 自治体共通の様式"})

    # ---------------------
    # Assert
    # ---------------------
    assert response.json() == [
        {
            "title": "横浜市 就労証明書（自治体共通の様式）",
            "url": "http://testserver/forms/yokohama-common.xlsx",
            "municipality": "横浜市",
            "form_type": "自治体共通の様式",
        }
    ]


@pytest.mark.parametrize(
    ("headers", "expected_prefix"),
    [
        ({"x-forwarded-proto": "https"}, "https://municipality.example/forms/"),
        ({}, "http://municipality.example/forms/"),
    ],
)
def test_search_url_follows_forwarded_proto(
    headers: dict[str, str], expected_prefix: str
) -> None:
    """プロキシが X-Forwarded-Proto を付けたときはその scheme で、なければ受けた要求の scheme で、様式の URL を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = TestClient(create_app(), base_url="http://municipality.example")

    # ---------------------
    # Act
    # ---------------------
    response = client.get(
        "/search", params={"q": "横浜市 自治体共通の様式"}, headers=headers
    )

    # ---------------------
    # Assert
    # ---------------------
    assert response.json()[0]["url"].startswith(expected_prefix)


def test_form_is_excel_with_headings_and_empty_answer_cells() -> None:
    """様式をダウンロードしたとき、見出しの右隣が空いた Excel を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/forms/yokohama-common.xlsx")

    # ---------------------
    # Assert
    # ---------------------
    assert response.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    sheet = load_workbook(BytesIO(response.content)).active
    assert sheet is not None
    name_cell = next(
        cell for row in sheet.iter_rows() for cell in row if cell.value == "氏名"
    )
    assert sheet.cell(row=name_cell.row, column=name_cell.column + 1).value is None


def test_own_form_uses_different_headings() -> None:
    """自治体独自の様式をダウンロードしたとき、共通様式と違う言い方の見出しが入っていること"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/forms/yokohama-own.xlsx")

    # ---------------------
    # Assert
    # ---------------------
    sheet = load_workbook(BytesIO(response.content)).active
    assert sheet is not None
    values = [cell.value for row in sheet.iter_rows() for cell in row]
    assert "雇用開始日" in values
    assert "入社日" not in values


def test_unknown_form_returns_404() -> None:
    """置いていない様式をダウンロードしようとしたとき、404 を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/forms/sapporo-common.xlsx")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 404
