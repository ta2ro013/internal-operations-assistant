import pytest
from fastapi.testclient import TestClient

from backoffice.app import create_app


def make_client() -> TestClient:
    return TestClient(create_app())


def make_certificate_application() -> dict[str, str | int]:
    return {
        "employee_id": "hanako.yamada@example.com",
        "name": "山田 花子",
        "department": "総務部",
        "hire_date": "2023-04-01",
        "purpose": "保育所の入所申込",
        "municipality": "横浜市",
        "form_type": "自治体共通の様式",
        "copies": 1,
        "needed_by": "2026-12-20",
    }


def test_application_types_returns_certificate_and_address() -> None:
    """/application/types を呼んだとき、就労証明書の交付申請と住所変更届をこの順で返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/application/types")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "certificate",
            "name": "就労証明書の交付申請",
            "description": "保育所の入所手続きなどに使う就労証明書の発行を依頼する",
            "path": "/application/certificate",
        },
        {
            "id": "address",
            "name": "住所変更届",
            "description": "引っ越して住所が変わったことを届け出る",
            "path": "/application/address",
        },
    ]


def test_employee_me_returns_demo_employee() -> None:
    """/employees/me を呼んだとき、デモ社員の情報を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/employees/me")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert response.json() == {
        "employee_id": "hanako.yamada@example.com",
        "name": "山田 花子",
        "department": "総務部",
        "hire_date": "2023-04-01",
    }


def test_post_certificate_returns_received() -> None:
    """正しい本文で就労証明書の交付申請を送ったとき、201 と status received を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.post(
        "/application/certificate", json=make_certificate_application()
    )

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 201
    assert response.json()["status"] == "received"
    assert response.json()["id"]


def test_post_certificate_without_municipality_returns_422() -> None:
    """必須項目の提出先の自治体が欠けた本文を送ったとき、422 を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()
    body = make_certificate_application()
    del body["municipality"]

    # ---------------------
    # Act
    # ---------------------
    response = client.post("/application/certificate", json=body)

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 422


def test_post_certificate_with_too_many_copies_returns_422() -> None:
    """部数が上限の 5 を超える 6 のとき、422 を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()
    body = make_certificate_application() | {"copies": 6}

    # ---------------------
    # Act
    # ---------------------
    response = client.post("/application/certificate", json=body)

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 422


def test_openapi_describes_certificate_application() -> None:
    """/openapi.json を呼んだとき、CertificateApplication に用途の enum と入社日の date 形式が含まれること"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/openapi.json")

    # ---------------------
    # Assert
    # ---------------------
    properties = response.json()["components"]["schemas"]["CertificateApplication"][
        "properties"
    ]
    assert properties["purpose"]["enum"] == [
        "保育所の入所申込",
        "保育所の継続申込",
        "その他",
    ]
    assert properties["hire_date"]["format"] == "date"


def make_address_change() -> dict[str, str]:
    return {
        "employee_id": "hanako.yamada@example.com",
        "name": "山田 花子",
        "new_address": "神奈川県横浜市中区1-2-3",
        "moved_on": "2026-11-01",
    }


def test_post_address_returns_received() -> None:
    """正しい本文で住所変更届を送ったとき、201 と status received を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.post("/application/address", json=make_address_change())

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 201
    assert response.json()["status"] == "received"


def test_post_address_without_new_address_returns_422() -> None:
    """必須項目の新しい住所が欠けた本文を送ったとき、422 を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()
    body = make_address_change()
    del body["new_address"]

    # ---------------------
    # Act
    # ---------------------
    response = client.post("/application/address", json=body)

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 422


def test_openapi_describes_address_change() -> None:
    """/openapi.json を呼んだとき、AddressChange に引っ越した日の date 形式が含まれること"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/openapi.json")

    # ---------------------
    # Assert
    # ---------------------
    schemas = response.json()["components"]["schemas"]
    assert schemas["AddressChange"]["properties"]["moved_on"]["format"] == "date"


def post_certificate(client: TestClient) -> str:
    response = client.post(
        "/application/certificate", json=make_certificate_application()
    )
    return response.json()["id"]


def test_get_certificate_returns_received_application() -> None:
    """受け付けた就労証明書の申請を受付番号で取ったとき、送った内容を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()
    receipt_id = post_certificate(client)

    # ---------------------
    # Act
    # ---------------------
    response = client.get(f"/application/certificate/{receipt_id}")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert response.json()["municipality"] == "横浜市"
    assert response.json()["hire_date"] == "2023-04-01"


def test_get_certificate_with_unknown_id_returns_404() -> None:
    """知らない受付番号で就労証明書の申請を取ったとき、404 を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/application/certificate/unknown")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 404


def test_company_returns_company_information() -> None:
    """/company を呼んだとき、事業所名・所在地・代表者名・電話番号を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()

    # ---------------------
    # Act
    # ---------------------
    response = client.get("/company")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert set(response.json()) == {"name", "address", "representative", "phone"}


def test_put_certificate_pdf_then_get_returns_same_pdf() -> None:
    """就労証明書の PDF を置いてから取ったとき、置いた PDF を application/pdf で返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()
    receipt_id = post_certificate(client)
    pdf = b"%PDF-1.7 sample"
    client.put(
        f"/application/certificate/{receipt_id}/pdf",
        content=pdf,
        headers={"content-type": "application/pdf"},
    )

    # ---------------------
    # Act
    # ---------------------
    response = client.get(f"/application/certificate/{receipt_id}/pdf")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content == pdf


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/application/certificate/{id}/pdf"),
        ("PUT", "/application/certificate/unknown/pdf"),
    ],
)
def test_certificate_pdf_not_found_returns_404(method: str, path: str) -> None:
    """PDF がまだない申請の PDF を取ったとき・知らない受付番号に PDF を置いたとき、404 を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    client = make_client()
    receipt_id = post_certificate(client)

    # ---------------------
    # Act
    # ---------------------
    response = client.request(method, path.format(id=receipt_id), content=b"%PDF-1.7")

    # ---------------------
    # Assert
    # ---------------------
    assert response.status_code == 404
