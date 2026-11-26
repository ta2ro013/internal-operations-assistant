from typing import Annotated, Literal, TypedDict
from uuid import UUID

from agent_framework import FunctionInvocationContext, FunctionTool, tool

from agent.backoffice import ApplicationReceipt, ApplicationType, Backoffice
from agent.filing.filer import CertificateFiler, CertificateResult
from agent.filing.progress import CertificateProgress
from agent.forms import FormDefinition, build_form_definition, with_submission_errors


class InvalidSubmission(TypedDict):
    """入力値の誤りで申請が受け付けられなかった結果。

    Attributes:
        status (Literal["invalid"]): 申請の状態。
        form (FormDefinition): 送った値と誤りの内容を入れた、出し直すフォームの項目定義。
    """

    status: Literal["invalid"]
    form: FormDefinition


def create_tools(backoffice: Backoffice, filer: CertificateFiler) -> list[FunctionTool]:
    """事務アシスタントが使うツールを作る。

    Args:
        backoffice (Backoffice): ツールが呼ぶ社内システムのクライアント。
        filer (CertificateFiler): 就労証明書を作る申請エージェント。

    Returns:
        list[FunctionTool]: 申請の種類の一覧、申請フォームの項目定義、申請の送信、就労証明書の作成のツール。
    """

    async def find_application(application_id: str) -> ApplicationType:
        for application in await backoffice.application_types():
            if application["id"] == application_id:
                return application
        raise ValueError(f"申請の種類が見つかりません: {application_id}")

    @tool
    async def list_application_types() -> list[ApplicationType]:
        """社内システムの申請の種類の一覧（ID・名前・説明）を返す"""
        return await backoffice.application_types()

    async def build_form(application: ApplicationType) -> FormDefinition:
        return build_form_definition(
            await backoffice.openapi(), application, await backoffice.employee()
        )

    @tool
    async def get_application_form(
        application_id: Annotated[str, "申請の種類の ID"],
    ) -> FormDefinition:
        """申請の種類の ID を受け取り、フォームの項目定義を返す"""
        return await build_form(await find_application(application_id))

    @tool(approval_mode="always_require")
    async def submit_application(
        application_id: Annotated[str, "申請の種類の ID"],
        values: Annotated[dict[str, str | int], "フォームの入力値"],
    ) -> ApplicationReceipt | InvalidSubmission:
        """申請の種類の ID とフォームの入力値を受け取り、社内システムに申請を送る。社員の承認が必要。
        入力値に誤りがあれば、出し直すフォームの項目定義を form に入れて返す"""
        application = await find_application(application_id)
        result = await backoffice.submit(application["path"], values)
        if result["status"] == "received":
            return result
        form = with_submission_errors(
            await build_form(application), values, result["detail"]
        )
        return {"status": "invalid", "form": form}

    @tool
    async def create_certificate(
        receipt_id: Annotated[str, "受け付けた就労証明書の申請の受付番号"],
        ctx: FunctionInvocationContext,
    ) -> CertificateResult:
        """受け付けた就労証明書の申請から、自治体の様式に書き込んだ就労証明書の PDF を作る"""
        checked_receipt_id = _checked_receipt_id(receipt_id)
        progress = CertificateProgress(ctx.kwargs["emit_event"])
        return await filer.create(checked_receipt_id, progress)

    return [
        list_application_types,
        get_application_form,
        submit_application,
        create_certificate,
    ]


def _checked_receipt_id(receipt_id: str) -> str:
    """LLM が渡した受付番号が UUID の形かを確かめ、決まった書き方にして返す。

    受付番号は社内システムの API のパスに入るので、「../company」のような値を通さない。
    """
    try:
        return str(UUID(receipt_id))
    except ValueError as error:
        raise ValueError(f"受付番号の形が正しくありません: {receipt_id}") from error
