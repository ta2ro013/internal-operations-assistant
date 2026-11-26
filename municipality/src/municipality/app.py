from typing import TypedDict

from fastapi import FastAPI, HTTPException, Request, Response
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from municipality.forms import FORMS, build_workbook, search_forms

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class SearchResult(TypedDict):
    """様式の検索結果。

    Attributes:
        title (str): 表題。
        url (str): 様式をダウンロードする URL。
        municipality (str): 市の名前。
        form_type (str): 様式の種類。
    """

    title: str
    url: str
    municipality: str
    form_type: str


def create_app() -> FastAPI:
    """自治体サイト（ダミー）のアプリを作る。

    Returns:
        FastAPI: 就労証明書の様式を探す窓口と、様式の Excel を返すアプリ。
    """
    app = FastAPI(title="municipality")
    # Azure Container Apps では、イングレスが https を終端して http で転送してくる。
    # 様式の URL を呼ばれたときの scheme（X-Forwarded-Proto）で作らないと、http の URL になって
    # エージェントのダウンロードの決まりに弾かれる。イングレスは送られてきた X-Forwarded-Proto を
    # 上書きし、このアプリは環境の内側からだけ呼べるので、どこから来たヘッダーも信じる
    app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/search")
    def search(q: str, request: Request) -> list[SearchResult]:
        return [
            {
                "title": form.title,
                "url": str(request.url_for("download_form", file_name=form.file_name)),
                "municipality": form.municipality,
                "form_type": form.form_type,
            }
            for form in search_forms(q)
        ]

    @app.get("/forms/{file_name}")
    def download_form(file_name: str) -> Response:
        form = next((form for form in FORMS if form.file_name == file_name), None)
        if form is None:
            raise HTTPException(404, "様式が見つかりません")
        return Response(build_workbook(form), media_type=XLSX_MEDIA_TYPE)

    return app


app = create_app()
