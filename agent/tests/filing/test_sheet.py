import zipfile
from datetime import date
from io import BytesIO

import pytest
from openpyxl import Workbook

from agent.backoffice import Company
from agent.filing.sheet import (
    FormReadError,
    apply_print_layout,
    certificate_values,
    fill_answer_cells,
    find_answer_cells,
    fit_to_page_width,
    open_form,
)

APPLICATION: dict[str, str | int | None] = {
    "employee_id": "hanako.yamada@example.com",
    "name": "山田 花子",
    "department": "総務部",
    "hire_date": "2023-04-01",
    "purpose": "保育所の入所申込",
    "purpose_detail": None,
    "municipality": "横浜市",
    "form_type": "自治体共通の様式",
    "copies": 1,
    "needed_by": "2026-12-20",
}
COMPANY: Company = {
    "name": "株式会社サンプル",
    "address": "神奈川県横浜市西区みなとみらい1-1-1",
    "representative": "代表取締役 佐藤 一郎",
    "phone": "045-000-0000",
}


def make_workbook() -> Workbook:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet["A1"] = "就労証明書"
    sheet["A3"] = "氏　　名"
    sheet["A4"] = "雇用開始日"
    sheet["A5"] = "所属"
    sheet.merge_cells("A5:B5")
    sheet["A6"] = "備考"
    return workbook


def test_find_answer_cells_uses_right_neighbor_of_heading() -> None:
    """見出しが見つかったとき、その右隣のセルを書き込み先にすること"""
    # ---------------------
    # Arrange
    # ---------------------
    workbook = make_workbook()

    # ---------------------
    # Act
    # ---------------------
    cells = find_answer_cells(workbook)

    # ---------------------
    # Assert
    # ---------------------
    assert cells["hire_date"] == ("Sheet", "B4")


def test_find_answer_cells_ignores_spaces_in_heading() -> None:
    """見出しの文字の間に空白（全角を含む）があるとき、空白を除いて見出しを探すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    workbook = make_workbook()

    # ---------------------
    # Act
    # ---------------------
    cells = find_answer_cells(workbook)

    # ---------------------
    # Assert
    # ---------------------
    assert cells["name"] == ("Sheet", "B3")


def test_find_answer_cells_skips_merged_heading_cells() -> None:
    """見出しが結合されたセルのとき、結合の右端の次のセルを書き込み先にすること"""
    # ---------------------
    # Arrange
    # ---------------------
    workbook = make_workbook()

    # ---------------------
    # Act
    # ---------------------
    cells = find_answer_cells(workbook)

    # ---------------------
    # Assert
    # ---------------------
    assert cells["department"] == ("Sheet", "C5")


def test_find_answer_cells_ignores_unknown_headings() -> None:
    """対応表にない見出しのとき、書き込み先にしないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    workbook = make_workbook()

    # ---------------------
    # Act
    # ---------------------
    cells = find_answer_cells(workbook)

    # ---------------------
    # Assert
    # ---------------------
    assert set(cells) == {"name", "hire_date", "department"}


def test_fill_answer_cells_writes_values_and_counts_them() -> None:
    """書き込み先と値を渡したとき、値があるところだけに書き、書いた数を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    workbook = make_workbook()
    cells = find_answer_cells(workbook)

    # ---------------------
    # Act
    # ---------------------
    written = fill_answer_cells(
        workbook, cells, {"name": "山田 花子", "hire_date": "2023年4月1日"}
    )

    # ---------------------
    # Assert
    # ---------------------
    sheet = workbook["Sheet"]
    assert written == 2
    assert sheet["B3"].value == "山田 花子"
    assert sheet["B4"].value == "2023年4月1日"
    assert sheet["C5"].value is None


def test_certificate_values_combines_application_company_and_today() -> None:
    """申請・会社・今日の日付から、書き込む値を作り、日付を和暦でない年月日の形にすること"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    values = certificate_values(APPLICATION, COMPANY, date(2026, 11, 25))

    # ---------------------
    # Assert
    # ---------------------
    assert values == {
        "company_name": "株式会社サンプル",
        "company_address": "神奈川県横浜市西区みなとみらい1-1-1",
        "representative": "代表取締役 佐藤 一郎",
        "phone": "045-000-0000",
        "name": "山田 花子",
        "department": "総務部",
        "hire_date": "2023年4月1日",
        "purpose": "保育所の入所申込",
        "municipality": "横浜市",
        "certified_on": "2026年11月25日",
    }


def test_certificate_values_uses_purpose_detail_for_other() -> None:
    """用途が「その他」で詳しい用途があるとき、用途に詳しい用途を入れること"""
    # ---------------------
    # Arrange
    # ---------------------
    application = APPLICATION | {"purpose": "その他", "purpose_detail": "学童保育"}

    # ---------------------
    # Act
    # ---------------------
    values = certificate_values(application, COMPANY, date(2026, 11, 25))

    # ---------------------
    # Assert
    # ---------------------
    assert values["purpose"] == "学童保育"


def test_merged_answer_area_is_written_at_its_top_left_cell() -> None:
    """見出しの右隣が結合された記入欄の途中のとき、結合の左上のセルを書き込み先にして書けること"""
    # ---------------------
    # Arrange
    # ---------------------
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet["A4"] = "氏名"
    sheet.merge_cells("B3:D4")
    cells = find_answer_cells(workbook)

    # ---------------------
    # Act
    # ---------------------
    written = fill_answer_cells(workbook, cells, {"name": "山田 花子"})

    # ---------------------
    # Assert
    # ---------------------
    assert cells["name"] == ("Sheet", "B3")
    assert written == 1
    assert sheet["B3"].value == "山田 花子"


def test_fit_to_page_width_makes_every_sheet_one_page_wide() -> None:
    """様式の印刷の横幅を合わせたとき、すべてのシートが横1ページに収まる設定になること"""
    # ---------------------
    # Arrange
    # ---------------------
    workbook = make_workbook()
    workbook.create_sheet("裏面")

    # ---------------------
    # Act
    # ---------------------
    fit_to_page_width(workbook)

    # ---------------------
    # Assert
    # ---------------------
    for sheet in workbook.worksheets:
        assert sheet.sheet_properties.pageSetUpPr is not None
        assert sheet.sheet_properties.pageSetUpPr.fitToPage is True
        assert sheet.page_setup.fitToWidth == 1
        assert sheet.page_setup.fitToHeight == 0


def layout_after(attempt: int) -> Workbook:
    workbook = make_workbook()
    cells = find_answer_cells(workbook)
    values = {"name": "山田 花子", "hire_date": "2023年4月1日"}
    fill_answer_cells(workbook, cells, values)
    apply_print_layout(workbook, attempt, cells, values)
    return workbook


def test_first_attempt_fits_width_in_portrait() -> None:
    """1回目のとき、用紙の向きは変えずに、横幅を1ページに収めること"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    sheet = layout_after(1)["Sheet"]

    # ---------------------
    # Assert
    # ---------------------
    assert sheet.page_setup.fitToWidth == 1
    assert sheet.page_setup.fitToHeight == 0
    assert sheet.page_setup.orientation != "landscape"


def test_second_attempt_turns_landscape_and_widens_answer_columns() -> None:
    """2回目のとき、用紙を横向きにし、書き込んだ欄の列幅を値が収まる幅まで広げること"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    sheet = layout_after(2)["Sheet"]

    # ---------------------
    # Assert
    # ---------------------
    assert sheet.page_setup.orientation == "landscape"
    assert sheet.page_setup.fitToWidth == 1
    # 「2023年4月1日」は全角を2文字分と数えて 14 文字分
    assert sheet.column_dimensions["B"].width >= 14


def test_third_attempt_fits_whole_page() -> None:
    """3回目以降のとき、横向きのまま、縦も横も1ページに収めること"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    sheet = layout_after(3)["Sheet"]

    # ---------------------
    # Assert
    # ---------------------
    assert sheet.page_setup.orientation == "landscape"
    assert sheet.page_setup.fitToWidth == 1
    assert sheet.page_setup.fitToHeight == 1


def workbook_bytes() -> bytes:
    workbook = Workbook()
    workbook.worksheets[0]["A1"] = "氏名"
    data = BytesIO()
    workbook.save(data)
    return data.getvalue()


def zip_with_entry(size: int) -> bytes:
    """size バイトの 0 を詰めた1件だけの zip を作る。よく縮むので、展開すると大きくなる。"""
    data = BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/bomb.xml", b"0" * size)
    return data.getvalue()


def test_open_form_returns_workbook() -> None:
    """Excel（.xlsx）の中身を渡したとき、読み込んだブックを返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    data = workbook_bytes()

    # ---------------------
    # Act
    # ---------------------
    workbook = open_form(data)

    # ---------------------
    # Assert
    # ---------------------
    sheet = workbook.active
    assert sheet is not None
    assert sheet["A1"].value == "氏名"


def test_open_form_rejects_too_large_unpacked_size() -> None:
    """展開すると上限を超える中身のとき、読み込まずに「大きすぎます」の FormReadError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    data = zip_with_entry(10_000)

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(FormReadError, match="大きすぎます"):
        open_form(data, max_unpacked_bytes=1_000)


@pytest.mark.parametrize(
    "data",
    [b"not a zip", zip_with_entry(10)],
)
def test_open_form_rejects_unreadable_content(data: bytes) -> None:
    """zip でない・Excel として読めない中身のとき、「読み込めませんでした」の FormReadError になること"""
    # ---------------------
    # Arrange・Act・Assert
    # ---------------------
    with pytest.raises(FormReadError, match="読み込めませんでした"):
        open_form(data)
