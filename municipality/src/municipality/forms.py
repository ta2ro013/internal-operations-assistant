from dataclasses import dataclass
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Border, Font, Side

COMMON = "自治体共通の様式"
OWN = "自治体独自の様式"

# 共通様式の見出し。本物の就労証明書の共通様式を参考にした簡略版
COMMON_HEADINGS = [
    "事業所名",
    "所在地",
    "代表者名",
    "電話番号",
    "氏名",
    "所属",
    "入社日",
    "用途",
    "提出先",
    "証明日",
]

# 独自様式は、同じ内容でも見出しの言い方と並びが違う
YOKOHAMA_OWN_HEADINGS = [
    "証明日",
    "事業所の名称",
    "事業所の所在地",
    "代表者氏名",
    "連絡先",
    "従業員氏名",
    "勤務部署",
    "雇用開始日",
    "使用目的",
    "提出先",
]


@dataclass(frozen=True)
class Form:
    """自治体サイトに置いている就労証明書の様式。

    Attributes:
        municipality (str): 市の名前（「横浜市」など）。
        form_type (str): 様式の種類（自治体共通の様式か、自治体独自の様式か）。
        file_name (str): ダウンロードするときのファイル名。
        headings (tuple[str, ...]): 様式に並ぶ見出し。
    """

    municipality: str
    form_type: str
    file_name: str
    headings: tuple[str, ...]

    @property
    def title(self) -> str:
        """検索結果に出す表題。"""
        return f"{self.municipality} 就労証明書（{self.form_type}）"


FORMS = [
    Form("横浜市", COMMON, "yokohama-common.xlsx", tuple(COMMON_HEADINGS)),
    Form("横浜市", OWN, "yokohama-own.xlsx", tuple(YOKOHAMA_OWN_HEADINGS)),
    Form("川崎市", COMMON, "kawasaki-common.xlsx", tuple(COMMON_HEADINGS)),
    Form("相模原市", COMMON, "sagamihara-common.xlsx", tuple(COMMON_HEADINGS)),
]


def search_forms(query: str) -> list[Form]:
    """検索の言葉に当てはまる様式を返す。

    市の名前は「市」を除いた部分（「横浜」など）が含まれていれば当てはまるとみなす。
    「独自」「共通」が含まれていれば、その種類の様式だけを返す。

    Args:
        query (str): 検索の言葉。

    Returns:
        list[Form]: 当てはまる様式。
    """
    if "独自" in query:
        form_types = {OWN}
    elif "共通" in query:
        form_types = {COMMON}
    else:
        form_types = {COMMON, OWN}
    return [
        form
        for form in FORMS
        if form.municipality.removesuffix("市") in query
        and form.form_type in form_types
    ]


def build_workbook(form: Form) -> bytes:
    """様式の Excel を組み立てる。見出しを A 列に、書き込む欄を B 列に置く。

    Args:
        form (Form): 組み立てる様式。

    Returns:
        bytes: Excel（.xlsx）の中身。
    """
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "就労証明書"
    sheet["A1"] = "就労証明書"
    sheet["A1"].font = Font(size=16, bold=True)
    sheet["A2"] = f"{form.municipality}（{form.form_type}）"
    sheet.column_dimensions["A"].width = 20
    sheet.column_dimensions["B"].width = 50
    thin = Side(style="thin")
    for offset, heading in enumerate(form.headings):
        row = 4 + offset
        sheet.cell(row=row, column=1, value=heading)
        for column in (1, 2):
            sheet.cell(row=row, column=column).border = Border(
                top=thin, bottom=thin, left=thin, right=thin
            )
    sheet.cell(
        row=5 + len(form.headings),
        column=1,
        value="上記のとおり相違ないことを証明します。",
    )
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
