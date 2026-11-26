from datetime import date
from uuid import uuid4

from fastapi import Body, FastAPI, HTTPException, Response

from backoffice.models import (
    AddressChange,
    ApplicationReceipt,
    ApplicationType,
    CertificateApplication,
    Company,
    Employee,
)

APPLICATION_TYPES = [
    ApplicationType(
        id="certificate",
        name="就労証明書の交付申請",
        description="保育所の入所手続きなどに使う就労証明書の発行を依頼する",
        path="/application/certificate",
    ),
    ApplicationType(
        id="address",
        name="住所変更届",
        description="引っ越して住所が変わったことを届け出る",
        path="/application/address",
    ),
]

# ログインがないので、全員を固定のデモ社員として扱う
DEMO_EMPLOYEE = Employee(
    employee_id="hanako.yamada@example.com",
    name="山田 花子",
    department="総務部",
    hire_date=date(2023, 4, 1),
)

DEMO_COMPANY = Company(
    name="株式会社サンプル",
    address="神奈川県横浜市西区みなとみらい1-1-1",
    representative="代表取締役 佐藤 一郎",
    phone="045-000-0000",
)


def create_app() -> FastAPI:
    """社内システム（ダミー）のアプリを作る。

    Returns:
        FastAPI: 申請の種類の一覧、就労証明書の交付申請と住所変更届、就労証明書の PDF の置き場、
            デモ社員と会社の情報を返すアプリ。
    """
    app = FastAPI(title="backoffice")
    # 受け付けた申請はメモリに置くだけ。再起動すると消える
    certificate_applications: dict[str, CertificateApplication] = {}
    certificate_pdfs: dict[str, bytes] = {}
    address_changes: list[AddressChange] = []

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/application/types")
    def application_types() -> list[ApplicationType]:
        return APPLICATION_TYPES

    @app.post("/application/certificate", status_code=201)
    def apply_certificate(application: CertificateApplication) -> ApplicationReceipt:
        receipt_id = str(uuid4())
        certificate_applications[receipt_id] = application
        return ApplicationReceipt(id=receipt_id, status="received")

    def find_certificate(receipt_id: str) -> CertificateApplication:
        if receipt_id not in certificate_applications:
            raise HTTPException(404, "申請が見つかりません")
        return certificate_applications[receipt_id]

    @app.get("/application/certificate/{receipt_id}")
    def get_certificate(receipt_id: str) -> CertificateApplication:
        return find_certificate(receipt_id)

    @app.put("/application/certificate/{receipt_id}/pdf", status_code=204)
    def put_certificate_pdf(
        receipt_id: str, pdf: bytes = Body(media_type="application/pdf")
    ) -> None:
        find_certificate(receipt_id)
        certificate_pdfs[receipt_id] = pdf

    @app.get("/application/certificate/{receipt_id}/pdf")
    def get_certificate_pdf(receipt_id: str) -> Response:
        if receipt_id not in certificate_pdfs:
            raise HTTPException(404, "PDF がまだありません")
        return Response(certificate_pdfs[receipt_id], media_type="application/pdf")

    @app.post("/application/address", status_code=201)
    def apply_address_change(application: AddressChange) -> ApplicationReceipt:
        address_changes.append(application)
        return ApplicationReceipt(id=str(uuid4()), status="received")

    @app.get("/employees/me")
    def employee_me() -> Employee:
        return DEMO_EMPLOYEE

    @app.get("/company")
    def company() -> Company:
        return DEMO_COMPANY

    return app


app = create_app()
