// 受付番号は UUID。それ以外の値で社内システムのほかのパスを呼ばれないよう、形を確かめる
const RECEIPT_ID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

/** 社内システム（backoffice）に置いた就労証明書の PDF を中継する。backoffice はブラウザから直接呼べないため */
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
): Promise<Response> {
  const { id } = await params;
  if (!RECEIPT_ID_PATTERN.test(id)) {
    return new Response("Not Found", { status: 404 });
  }
  // 社内システムの URL はサーバー側で実行時に読む。Docker では http://backoffice:8000
  const backofficeUrl = process.env.BACKOFFICE_URL ?? "http://localhost:8001";
  const upstream = await fetch(
    `${backofficeUrl}/application/certificate/${id}/pdf`,
  );
  if (!upstream.ok) {
    return new Response("Not Found", { status: 404 });
  }
  return new Response(upstream.body, {
    headers: {
      "content-type": "application/pdf",
      "content-disposition": `attachment; filename="certificate.pdf"; filename*=UTF-8''${encodeURIComponent("就労証明書.pdf")}`,
    },
  });
}
