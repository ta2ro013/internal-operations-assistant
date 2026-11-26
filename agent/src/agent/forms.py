from collections.abc import Mapping, Sequence
from typing import Any, Literal, NotRequired, TypedDict

from agent.backoffice import ApplicationType, SubmissionError

FieldType = Literal["text", "date", "number", "select"]


class FormField(TypedDict):
    """フォームの1項目。

    Attributes:
        name (str): 申請 API に送るときの項目名。
        label (str): 画面に出す表示名。
        type (FieldType): 入力欄の種類。
        required (bool): 必須かどうか。
        options (list[str] | None): select の選択肢。select でなければ None。
        default (str | int | None): 入力欄の初期値。
        error (str): 送った値の誤りの内容。誤りがなければない。
    """

    name: str
    label: str
    type: FieldType
    required: bool
    options: list[str] | None
    default: str | int | None
    error: NotRequired[str]


class FormDefinition(TypedDict):
    """申請フォームの項目定義。

    Attributes:
        application_id (str): 申請の種類の ID。
        title (str): フォームの見出し。
        fields (list[FormField]): 並び順どおりの項目。
    """

    application_id: str
    title: str
    fields: list[FormField]


def build_form_definition(
    openapi: dict[str, Any], application: ApplicationType, employee: Mapping[str, str]
) -> FormDefinition:
    """申請 API の OpenAPI から、申請フォームの項目定義を組み立てる。

    Args:
        openapi (dict[str, Any]): 社内システムの OpenAPI。
        application (ApplicationType): フォームを作る申請の種類。
        employee (Mapping[str, str]): 社員情報。同じ名前の項目の初期値に使う。

    Returns:
        FormDefinition: 申請フォームの項目定義。

    Raises:
        ValueError: 申請の種類の path の POST が OpenAPI にないとき。
    """
    path = application["path"]
    try:
        body = openapi["paths"][path]["post"]["requestBody"]
        schema = _resolve(openapi, body["content"]["application/json"]["schema"])
    except KeyError as error:
        raise ValueError(f"申請 API が OpenAPI にありません: {path}") from error

    required_names = set(schema.get("required", []))
    fields = [
        _build_field(openapi, name, prop, name in required_names, employee)
        for name, prop in schema.get("properties", {}).items()
    ]
    return {
        "application_id": application["id"],
        "title": application["name"],
        "fields": fields,
    }


def with_submission_errors(
    definition: FormDefinition,
    values: Mapping[str, str | int],
    errors: Sequence[SubmissionError],
) -> FormDefinition:
    """申請 API が受け付けなかった入力値と誤りの内容を、出し直すフォームの項目定義に入れる。

    Args:
        definition (FormDefinition): 元の項目定義。
        values (Mapping[str, str | int]): 送った入力値。送っていない項目は空にする。
        errors (Sequence[SubmissionError]): 申請 API が返した誤りの一覧。本文の項目を指さない誤りは使わない。

    Returns:
        FormDefinition: 各項目の初期値を送った値にし、誤りのある項目に誤りの内容を付けた項目定義。
    """
    messages = {
        error["loc"][1]: _error_message(error)
        for error in errors
        if len(error["loc"]) == 2 and error["loc"][0] == "body"
    }
    fields: list[FormField] = []
    for field in definition["fields"]:
        filled: FormField = {**field, "default": values.get(field["name"])}
        if field["name"] in messages:
            filled["error"] = messages[field["name"]]
        fields.append(filled)
    return {**definition, "fields": fields}


def _error_message(error: SubmissionError) -> str:
    """申請 API の誤りを、社員に見せる日本語の内容にする。"""
    ctx = error.get("ctx", {})
    match error["type"]:
        case "missing":
            return "入力してください"
        case "greater_than_equal":
            return f"{ctx.get('ge')} 以上にしてください"
        case "less_than_equal":
            return f"{ctx.get('le')} 以下にしてください"
        case "literal_error":
            return "選択肢から選んでください"
        case kind if kind.startswith("date_"):
            return "日付を正しく入力してください"
        case kind if kind.startswith("int_"):
            return "整数で入力してください"
        case _:
            return "入力内容を確かめてください"


def _build_field(
    openapi: dict[str, Any],
    name: str,
    prop: dict[str, Any],
    is_required: bool,
    employee: Mapping[str, str],
) -> FormField:
    value_schema = _resolve(openapi, _without_null(prop))
    enum = value_schema.get("enum")
    return {
        "name": name,
        "label": prop.get("title", name),
        "type": "select" if enum else _field_type(value_schema),
        "required": is_required,
        "options": list(enum) if enum else None,
        "default": employee.get(name, prop.get("default")),
    }


def _without_null(prop: dict[str, Any]) -> dict[str, Any]:
    """Optional の項目（anyOf に null を含む）なら、null でない方のスキーマを返す。"""
    if "anyOf" not in prop:
        return prop
    return next(item for item in prop["anyOf"] if item.get("type") != "null")


def _resolve(openapi: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    """$ref なら、components/schemas の参照先を返す。"""
    if "$ref" not in schema:
        return schema
    name = schema["$ref"].removeprefix("#/components/schemas/")
    return openapi["components"]["schemas"][name]


def _field_type(schema: dict[str, Any]) -> FieldType:
    if schema.get("type") == "string" and schema.get("format") == "date":
        return "date"
    if schema.get("type") in ("integer", "number"):
        return "number"
    return "text"
