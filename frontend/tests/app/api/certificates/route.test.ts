import { afterEach, expect, it, vi } from "vitest";
import { GET } from "@/app/api/certificates/[id]/route";

const receiptId = "0b8f3f3e-7d1c-4c3a-9f4e-1a2b3c4d5e6f";

function call(id: string) {
  return GET(new Request(`http://localhost/api/certificates/${id}`), {
    params: Promise.resolve({ id }),
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

it("PDF があるとき、社内システムの PDF をダウンロードできる形で返すこと", async () => {
  // ---------------------
  // Arrange
  // ---------------------
  const fetchMock = vi.fn(
    async () =>
      new Response("%PDF-1.7", {
        headers: { "content-type": "application/pdf" },
      }),
  );
  vi.stubGlobal("fetch", fetchMock);

  // ---------------------
  // Act
  // ---------------------
  const response = await call(receiptId);

  // ---------------------
  // Assert
  // ---------------------
  expect(fetchMock).toHaveBeenCalledWith(
    `http://localhost:8001/application/certificate/${receiptId}/pdf`,
  );
  expect(response.status).toBe(200);
  expect(response.headers.get("content-type")).toBe("application/pdf");
  expect(response.headers.get("content-disposition")).toContain("attachment");
  expect(await response.text()).toBe("%PDF-1.7");
});

it("社内システムに PDF がないとき、404 を返すこと", async () => {
  // ---------------------
  // Arrange
  // ---------------------
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response("not found", { status: 404 })),
  );

  // ---------------------
  // Act
  // ---------------------
  const response = await call(receiptId);

  // ---------------------
  // Assert
  // ---------------------
  expect(response.status).toBe(404);
});

it("受付番号の形でない値のとき、社内システムに問い合わせずに 404 を返すこと", async () => {
  // ---------------------
  // Arrange
  // ---------------------
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);

  // ---------------------
  // Act
  // ---------------------
  const response = await call("..%2Fcompany");

  // ---------------------
  // Assert
  // ---------------------
  expect(response.status).toBe(404);
  expect(fetchMock).not.toHaveBeenCalled();
});
