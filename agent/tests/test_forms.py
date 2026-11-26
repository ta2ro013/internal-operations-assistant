from typing import Any

import pytest

from agent.backoffice import ApplicationType, SubmissionError
from agent.forms import FormDefinition, build_form_definition, with_submission_errors

APPLICATION: ApplicationType = {
    "id": "sample",
    "name": "サンプル申請",
    "description": "テスト用の申請",
    "path": "/application/sample",
}


def make_openapi(
    properties: dict[str, Any], required: list[str] | None = None
) -> dict[str, Any]:
    """申請 API の本文のスキーマを $ref で参照する、小さな OpenAPI を作る。"""
    return {
        "paths": {
            "/application/sample": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Sample"}
                            }
                        }
                    }
                }
            }
        },
        "components": {
            "schemas": {
                "Sample": {
                    "type": "object",
                    "properties": properties,
                    "required": required or [],
                }
            }
        },
    }


def test_build_form_definition_uses_title_as_label() -> None:
    """項目に title があるとき、それが表示名になること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi({"name": {"type": "string", "title": "氏名"}})

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {})

    # ---------------------
    # Assert
    # ---------------------
    assert definition["fields"][0]["label"] == "氏名"


def test_build_form_definition_turns_enum_into_select() -> None:
    """項目に enum があるとき、select になり、選択肢に enum の値が入ること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi(
        {"purpose": {"type": "string", "title": "用途", "enum": ["入所", "継続"]}}
    )

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {})

    # ---------------------
    # Assert
    # ---------------------
    field = definition["fields"][0]
    assert field["type"] == "select"
    assert field["options"] == ["入所", "継続"]


@pytest.mark.parametrize(
    ("schema", "expected_type"),
    [
        ({"type": "string", "format": "date"}, "date"),
        ({"type": "integer"}, "number"),
        ({"type": "number"}, "number"),
        ({"type": "string"}, "text"),
    ],
)
def test_build_form_definition_maps_schema_type(
    schema: dict[str, Any], expected_type: str
) -> None:
    """項目の型が date・integer・number・string のとき、それぞれ date・number・number・text になること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi({"value": schema})

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {})

    # ---------------------
    # Assert
    # ---------------------
    assert definition["fields"][0]["type"] == expected_type


def test_build_form_definition_reads_referenced_schema() -> None:
    """本文のスキーマが $ref で参照されているとき、参照先の項目を読み取り、申請の名前を見出しにすること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi({"name": {"type": "string", "title": "氏名"}}, ["name"])

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {})

    # ---------------------
    # Assert
    # ---------------------
    assert definition == {
        "application_id": "sample",
        "title": "サンプル申請",
        "fields": [
            {
                "name": "name",
                "label": "氏名",
                "type": "text",
                "required": True,
                "options": None,
                "default": None,
            }
        ],
    }


def test_build_form_definition_rejects_unknown_path() -> None:
    """申請の種類の path が OpenAPI にないとき、ValueError になること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi({"name": {"type": "string"}})
    application: ApplicationType = {**APPLICATION, "path": "/application/unknown"}

    # ---------------------
    # Act・Assert
    # ---------------------
    with pytest.raises(ValueError, match="/application/unknown"):
        build_form_definition(openapi, application, {})


def test_build_form_definition_treats_nullable_as_optional() -> None:
    """anyOf に null を含む項目のとき、必須でなく、null でない方の型になること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi(
        {
            "needed_by": {
                "anyOf": [{"type": "string", "format": "date"}, {"type": "null"}],
                "title": "必要な日",
            }
        }
    )

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {})

    # ---------------------
    # Assert
    # ---------------------
    field = definition["fields"][0]
    assert field["required"] is False
    assert field["type"] == "date"


def test_build_form_definition_fills_default_from_employee() -> None:
    """社員情報に同じ名前の値がある項目のとき、その値が初期値に入ること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi({"name": {"type": "string", "default": "名無し"}})

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {"name": "山田 花子"})

    # ---------------------
    # Assert
    # ---------------------
    assert definition["fields"][0]["default"] == "山田 花子"


def test_build_form_definition_fills_default_from_schema() -> None:
    """社員情報になく、スキーマに default がある項目のとき、それが初期値に入ること"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi({"copies": {"type": "integer", "default": 1}})

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {"name": "山田 花子"})

    # ---------------------
    # Assert
    # ---------------------
    assert definition["fields"][0]["default"] == 1


def test_build_form_definition_keeps_property_order() -> None:
    """スキーマに複数の項目があるとき、properties の順に並ぶこと"""
    # ---------------------
    # Arrange
    # ---------------------
    openapi = make_openapi(
        {
            "municipality": {"type": "string"},
            "name": {"type": "string"},
            "copies": {"type": "integer"},
        }
    )

    # ---------------------
    # Act
    # ---------------------
    definition = build_form_definition(openapi, APPLICATION, {})

    # ---------------------
    # Assert
    # ---------------------
    assert [field["name"] for field in definition["fields"]] == [
        "municipality",
        "name",
        "copies",
    ]


def make_definition() -> FormDefinition:
    """氏名・部数・提出先の自治体の3項目がある項目定義を作る。"""
    openapi = make_openapi(
        {
            "name": {"type": "string", "title": "氏名"},
            "copies": {"type": "integer", "title": "部数", "default": 1},
            "municipality": {"type": "string", "title": "提出先の自治体"},
        },
        required=["name", "municipality"],
    )
    return build_form_definition(openapi, APPLICATION, {"name": "山田 花子"})


def test_with_submission_errors_fills_submitted_values() -> None:
    """送った入力値があるとき、各項目の初期値が送った値になり、送っていない項目は空になること"""
    # ---------------------
    # Arrange
    # ---------------------
    definition = make_definition()

    # ---------------------
    # Act
    # ---------------------
    result = with_submission_errors(definition, {"name": "山田 太郎", "copies": 6}, [])

    # ---------------------
    # Assert
    # ---------------------
    assert [field["default"] for field in result["fields"]] == ["山田 太郎", 6, None]


def test_with_submission_errors_attaches_error_to_field() -> None:
    """誤りの loc が項目を指すとき、その項目にだけ誤りの内容が付くこと"""
    # ---------------------
    # Arrange
    # ---------------------
    definition = make_definition()
    detail: list[SubmissionError] = [
        {"type": "missing", "loc": ["body", "municipality"], "msg": "Field required"}
    ]

    # ---------------------
    # Act
    # ---------------------
    result = with_submission_errors(definition, {"name": "山田 花子"}, detail)

    # ---------------------
    # Assert
    # ---------------------
    assert [field.get("error") for field in result["fields"]] == [
        None,
        None,
        "入力してください",
    ]


@pytest.mark.parametrize(
    ("error_type", "ctx", "message"),
    [
        ("missing", {}, "入力してください"),
        ("greater_than_equal", {"ge": 1}, "1 以上にしてください"),
        ("less_than_equal", {"le": 5}, "5 以下にしてください"),
        ("literal_error", {}, "選択肢から選んでください"),
        ("date_from_datetime_parsing", {}, "日付を正しく入力してください"),
        ("int_parsing", {}, "整数で入力してください"),
        ("string_too_long", {}, "入力内容を確かめてください"),
    ],
)
def test_with_submission_errors_translates_error_type(
    error_type: str, ctx: dict[str, object], message: str
) -> None:
    """誤りの種類ごとに、社員に見せる日本語の内容になること"""
    # ---------------------
    # Arrange
    # ---------------------
    definition = make_definition()
    detail: list[SubmissionError] = [
        {"type": error_type, "loc": ["body", "copies"], "msg": "English", "ctx": ctx}
    ]

    # ---------------------
    # Act
    # ---------------------
    result = with_submission_errors(definition, {}, detail)

    # ---------------------
    # Assert
    # ---------------------
    assert result["fields"][1].get("error") == message


@pytest.mark.parametrize(
    "loc",
    [["body"], ["body", "unknown"], ["query", "copies"], []],
)
def test_with_submission_errors_ignores_error_not_for_field(
    loc: list[str | int],
) -> None:
    """誤りの loc が本文の項目を指さないとき、どの項目にも誤りが付かないこと"""
    # ---------------------
    # Arrange
    # ---------------------
    definition = make_definition()
    detail: list[SubmissionError] = [
        {"type": "missing", "loc": loc, "msg": "Field required"}
    ]

    # ---------------------
    # Act
    # ---------------------
    result = with_submission_errors(definition, {}, detail)

    # ---------------------
    # Assert
    # ---------------------
    assert all("error" not in field for field in result["fields"])
