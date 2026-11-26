from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class ApplicationType(BaseModel):
    """申請の種類。

    Attributes:
        id (str): 申請の種類の ID。
        name (str): 申請の名前。
        description (str): どんなときに使う申請か。
        path (str): 申請を受け付ける API のパス。
    """

    id: str
    name: str
    description: str
    path: str


class Employee(BaseModel):
    """社員の情報。

    Attributes:
        employee_id (str): 社員 ID。
        name (str): 氏名。
        department (str): 所属。
        hire_date (date): 入社日。
    """

    employee_id: str
    name: str
    department: str
    hire_date: date


class CertificateApplication(BaseModel):
    """就労証明書の交付申請。項目の並び順と title が、そのままフォームの並び順と表示名になる。"""

    employee_id: str = Field(title="社員 ID")
    name: str = Field(title="氏名")
    department: str = Field(title="所属")
    hire_date: date = Field(title="入社日")
    purpose: Literal["保育所の入所申込", "保育所の継続申込", "その他"] = Field(
        title="用途"
    )
    purpose_detail: str | None = Field(default=None, title="用途（その他の場合）")
    municipality: str = Field(title="提出先の自治体")
    form_type: Literal["自治体共通の様式", "自治体独自の様式"] = Field(title="様式")
    copies: int = Field(default=1, ge=1, le=5, title="部数")
    needed_by: date = Field(title="必要な日")


class AddressChange(BaseModel):
    """住所変更届。項目の並び順と title が、そのままフォームの並び順と表示名になる。"""

    employee_id: str = Field(title="社員 ID")
    name: str = Field(title="氏名")
    new_address: str = Field(title="新しい住所")
    moved_on: date = Field(title="引っ越した日")


class Company(BaseModel):
    """会社の情報。就労証明書の事業所の欄に使う。

    Attributes:
        name (str): 事業所名。
        address (str): 所在地。
        representative (str): 代表者名。
        phone (str): 電話番号。
    """

    name: str
    address: str
    representative: str
    phone: str


class ApplicationReceipt(BaseModel):
    """申請を受け付けた結果。

    Attributes:
        id (str): 受け付けた申請の ID。
        status (Literal["received"]): 申請の状態。
    """

    id: str
    status: Literal["received"]
