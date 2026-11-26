import json

import httpx
import pytest
from agent_framework import FunctionTool

from agent.backoffice import Backoffice
from agent.tools import create_tools
from tests.fakes import make_test_filer

OPENAPI = {
    "paths": {
        "/application/certificate": {
            "post": {
                "requestBody": {
                    "content": {
                        "application/json": {
                            "schema": {
                                "$ref": "#/components/schemas/CertificateApplication"
                            }
                        }
                    }
                }
            }
        }
    },
    "components": {
        "schemas": {
            "CertificateApplication": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "title": "氏名"},
                    "municipality": {"type": "string", "title": "提出先の自治体"},
                },
                "required": ["name", "municipality"],
            }
        }
    },
}

RESPONSES = {
    "/application/types": [
        {
            "id": "certificate",
            "name": "就労証明書の交付申請",
            "description": "保育所の入所手続きなどに使う就労証明書の発行を依頼する",
            "path": "/application/certificate",
        }
    ],
    "/openapi.json": OPENAPI,
    "/employees/me": {
        "employee_id": "hanako.yamada@example.com",
        "name": "山田 花子",
        "department": "総務部",
        "hire_date": "2023-04-01",
    },
}


RECEIPT = {"id": "receipt-1", "status": "received"}
INVALID_DETAIL = [
    {"type": "missing", "loc": ["body", "municipality"], "msg": "Field required"}
]

# 偽の backoffice が受け取った申請の本文
posted_bodies: list[dict[str, object]] = []


def fake_backoffice(request: httpx.Request) -> httpx.Response:
    if request.method == "POST" and request.url.path == "/application/certificate":
        body = json.loads(request.content)
        posted_bodies.append(body)
        if "municipality" not in body:
            return httpx.Response(422, json={"detail": INVALID_DETAIL})
        return httpx.Response(201, json=RECEIPT)
    if request.method != "GET" or request.url.path not in RESPONSES:
        return httpx.Response(404)
    return httpx.Response(200, json=RESPONSES[request.url.path])


def make_backoffice() -> Backoffice:
    http = httpx.AsyncClient(
        base_url="http://backoffice", transport=httpx.MockTransport(fake_backoffice)
    )
    return Backoffice("http://backoffice", http)


def tool_named(name: str) -> FunctionTool:
    return {
        tool.name: tool for tool in create_tools(make_backoffice(), make_test_filer())
    }[name]


@pytest.mark.anyio
async def test_get_application_form_returns_definition_with_employee_values() -> None:
    """就労証明書の ID を渡したとき、申請の名前を見出しにし、氏名に社員の名前が入った項目定義を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    get_application_form = tool_named("get_application_form")

    # ---------------------
    # Act
    # ---------------------
    definition = await get_application_form(application_id="certificate")

    # ---------------------
    # Assert
    # ---------------------
    assert get_application_form.name == "get_application_form"
    assert definition["title"] == "就労証明書の交付申請"
    assert definition["fields"][0]["default"] == "山田 花子"


@pytest.mark.anyio
async def test_get_application_form_rejects_unknown_id() -> None:
    """知らない申請の種類の ID を渡したとき、ValueError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    get_application_form = tool_named("get_application_form")

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(ValueError, match="申請の種類が見つかりません: unknown"):
        await get_application_form(application_id="unknown")


def test_submit_application_requires_approval() -> None:
    """申請送信ツールを作ったとき、実行に社員の承認が必要なツールになっていること"""
    # ---------------------
    # Arrange・Act
    # ---------------------
    submit_application = tool_named("submit_application")

    # ---------------------
    # Assert
    # ---------------------
    assert submit_application.name == "submit_application"
    assert submit_application.approval_mode == "always_require"


@pytest.mark.anyio
async def test_submit_application_posts_values_and_returns_receipt() -> None:
    """就労証明書の ID と入力値を渡したとき、申請 API に入力値を送り、受付の結果を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    submit_application = tool_named("submit_application")
    values = {"municipality": "横浜市", "copies": 2}
    posted_bodies.clear()

    # ---------------------
    # Act
    # ---------------------
    result = await submit_application(application_id="certificate", values=values)

    # ---------------------
    # Assert
    # ---------------------
    assert posted_bodies == [values]
    assert result == RECEIPT


@pytest.mark.anyio
async def test_submit_application_returns_form_with_errors_on_422() -> None:
    """申請 API が 422 を返したとき、送った値と誤りの内容を入れた、出し直す用の項目定義を返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    submit_application = tool_named("submit_application")

    # ---------------------
    # Act
    # ---------------------
    result = await submit_application(
        application_id="certificate", values={"name": "山田 太郎"}
    )

    # ---------------------
    # Assert
    # ---------------------
    assert result["status"] == "invalid"
    assert result["form"]["title"] == "就労証明書の交付申請"
    assert result["form"]["fields"] == [
        {
            "name": "name",
            "label": "氏名",
            "type": "text",
            "required": True,
            "options": None,
            "default": "山田 太郎",
        },
        {
            "name": "municipality",
            "label": "提出先の自治体",
            "type": "text",
            "required": True,
            "options": None,
            "default": None,
            "error": "入力してください",
        },
    ]


@pytest.mark.anyio
async def test_submit_application_rejects_unknown_id() -> None:
    """知らない申請の種類の ID を渡したとき、ValueError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    submit_application = tool_named("submit_application")

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(ValueError, match="申請の種類が見つかりません: unknown"):
        await submit_application(application_id="unknown", values={})


@pytest.mark.anyio
async def test_list_application_types_returns_types_from_backoffice() -> None:
    """申請の種類の一覧を求めたとき、社内システムの一覧をそのまま返すこと"""
    # ---------------------
    # Arrange
    # ---------------------
    list_application_types = tool_named("list_application_types")

    # ---------------------
    # Act
    # ---------------------
    application_types = await list_application_types()

    # ---------------------
    # Assert
    # ---------------------
    assert application_types == RESPONSES["/application/types"]
