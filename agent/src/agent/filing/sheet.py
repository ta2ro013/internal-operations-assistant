import re
import zipfile
from collections.abc import Mapping
from datetime import date
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

from agent.backoffice import Company

# 書き込む値の名前と、様式の見出しの言い方の対応表。自治体によって言い方が違うので、いくつか持つ
FIELD_HEADINGS: dict[str, tuple[str, ...]] = {
    "company_name": ("事業所名", "事業所の名称"),
    "company_address": ("所在地", "事業所の所在地"),
    "representative": ("代表者名", "代表者氏名"),
    "phone": ("電話番号", "連絡先"),
    "name": ("氏名", "従業員氏名"),
    "department": ("所属", "勤務部署"),
    "hire_date": ("入社日", "雇用開始日"),
    "purpose": ("用途", "使用目的"),
    "municipality": ("提出先",),
    "certified_on": ("証明日",),
}

HEADING_TO_FIELD = {
    heading: field for field, headings in FIELD_HEADINGS.items() for heading in headings
}

# 様式を展開したときの大きさの上限。ふつうの様式は数 MB に収まる
MAX_UNPACKED_BYTES = 50 * 1024 * 1024
_READ_CHUNK_BYTES = 64 * 1024


class FormReadError(Exception):
    """様式を読み込めなかった。メッセージはそのまま進捗カードに出す。"""


def open_form(data: bytes, max_unpacked_bytes: int = MAX_UNPACKED_BYTES) -> Workbook:
    """ダウンロードした様式の Excel を読み込む。

    外から取ったファイルなので、展開すると巨大になるもの（zip 爆弾）を読み込む前に弾く。
    zip の見出しに書かれた大きさは偽れるので、実際に展開しながら数える。
    時間がかかるので、イベントループの外（asyncio.to_thread）で呼ぶ。

    Args:
        data (bytes): Excel（.xlsx）の中身。
        max_unpacked_bytes (int): 展開したときの大きさの上限。

    Returns:
        Workbook: 読み込んだ様式。

    Raises:
        FormReadError: 展開すると大きすぎる、または Excel として読めないとき。
    """
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            unpacked = 0
            for info in archive.infolist():
                with archive.open(info) as entry:
                    while chunk := entry.read(_READ_CHUNK_BYTES):
                        unpacked += len(chunk)
                        if unpacked > max_unpacked_bytes:
                            raise FormReadError("様式のファイルが大きすぎます")
        return load_workbook(BytesIO(data))
    except FormReadError:
        raise
    except Exception as error:
        raise FormReadError("様式を読み込めませんでした") from error


AnswerCells = dict[str, tuple[str, str]]
"""書き込む値の名前と、書き込み先（シート名とセルの番地）の組"""


def _normalize(text: str) -> str:
    """見出しの空白（全角を含む）を取り除く。「氏　　名」を「氏名」として扱うため。"""
    return re.sub(r"\s", "", text)


def find_answer_cells(workbook: Workbook) -> AnswerCells:
    """様式の中から見出しを探し、書き込み先を決める。

    見出しの右隣のセルを書き込み先にする。見出しが結合されたセルなら、結合の右端の次にする。
    書き込み先が結合された記入欄の途中なら、その記入欄の左上のセルにする。
    同じ見出しが何度も出てきたら、最初のものを使う。

    Args:
        workbook (Workbook): 様式。

    Returns:
        AnswerCells: 書き込む値の名前と、書き込み先の組。
    """
    cells: AnswerCells = {}
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                if not isinstance(cell.value, str):
                    continue
                field = HEADING_TO_FIELD.get(_normalize(cell.value))
                if field is None or field in cells or cell.column is None:
                    continue
                last_column = next(
                    (
                        merged.max_col
                        for merged in sheet.merged_cells.ranges
                        if cell.coordinate in merged
                    ),
                    cell.column,
                )
                answer = f"{get_column_letter(last_column + 1)}{cell.row}"
                # 記入欄が結合されていれば、値を書けるのは結合の左上のセルだけ
                answer = next(
                    (
                        merged.start_cell.coordinate
                        for merged in sheet.merged_cells.ranges
                        if answer in merged
                    ),
                    answer,
                )
                cells[field] = (sheet.title, answer)
    return cells


def fill_answer_cells(
    workbook: Workbook, cells: AnswerCells, values: Mapping[str, str]
) -> int:
    """書き込み先に値を書く。値がない項目は書かない。

    Args:
        workbook (Workbook): 様式。
        cells (AnswerCells): 書き込み先。
        values (Mapping[str, str]): 書き込む値。

    Returns:
        int: 書いたセルの数。
    """
    written = 0
    for field, (sheet_title, coordinate) in cells.items():
        if field in values:
            workbook[sheet_title][coordinate] = values[field]
            written += 1
    return written


def _japanese_date(value: str | date) -> str:
    parsed = value if isinstance(value, date) else date.fromisoformat(value)
    return f"{parsed.year}年{parsed.month}月{parsed.day}日"


def certificate_values(
    application: Mapping[str, str | int | None], company: Company, today: date
) -> dict[str, str]:
    """就労証明書に書く値を、申請・会社の情報・今日の日付から作る。

    Args:
        application (Mapping[str, str | int | None]): 就労証明書の交付申請の内容。
        company (Company): 会社の情報。
        today (date): 証明日にする日付。

    Returns:
        dict[str, str]: 書き込む値の名前と値の組。
    """
    purpose = str(application["purpose"])
    if purpose == "その他" and application.get("purpose_detail"):
        purpose = str(application["purpose_detail"])
    return {
        "company_name": company["name"],
        "company_address": company["address"],
        "representative": company["representative"],
        "phone": company["phone"],
        "name": str(application["name"]),
        "department": str(application["department"]),
        "hire_date": _japanese_date(str(application["hire_date"])),
        "purpose": purpose,
        "municipality": str(application["municipality"]),
        "certified_on": _japanese_date(today),
    }


def fit_to_page_width(workbook: Workbook) -> None:
    """どのシートも、印刷（PDF）の横幅が1ページに収まるようにする。縦は何ページでもよい。

    様式の列幅の合計が用紙より広いと、記入欄の列が次のページに送られ、見出しと値が別のページになるため。

    Args:
        workbook (Workbook): 様式。
    """
    for sheet in workbook.worksheets:
        if sheet.sheet_properties.pageSetUpPr is None:
            sheet.sheet_properties.pageSetUpPr = PageSetupProperties()
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0


def _display_width(text: str) -> int:
    """列幅の目安。全角の文字は2文字分と数える。"""
    return sum(1 if ord(char) < 0x80 else 2 for char in text)


def apply_print_layout(
    workbook: Workbook,
    attempt: int,
    cells: AnswerCells,
    values: Mapping[str, str],
) -> None:
    """PDF にする前の印刷の設定をする。うまくいかず作り直すたびに、直し方を強める。

    - 1回目：用紙の向きは変えずに、横幅を1ページに収める
    - 2回目：用紙を横向きにし、書き込んだ欄の列幅を値が収まる幅まで広げる
    - 3回目以降：2回目に加えて、縦も1ページに収める

    Args:
        workbook (Workbook): 書き込んだあとの様式。
        attempt (int): 何回目か（1 から）。
        cells (AnswerCells): 書き込み先。
        values (Mapping[str, str]): 書き込んだ値。
    """
    fit_to_page_width(workbook)
    if attempt < 2:
        return
    for field, (sheet_title, coordinate) in cells.items():
        if field not in values:
            continue
        sheet = workbook[sheet_title]
        column = sheet[coordinate].column_letter
        needed = _display_width(values[field]) + 2
        current = sheet.column_dimensions[column].width or 0
        sheet.column_dimensions[column].width = max(current, needed)
    for sheet in workbook.worksheets:
        sheet.page_setup.orientation = "landscape"
        if attempt >= 3:
            sheet.page_setup.fitToHeight = 1
