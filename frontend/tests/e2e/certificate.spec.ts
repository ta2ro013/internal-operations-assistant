import { expect, type Page, test } from "@playwright/test";

/** 就労証明書を頼み、提出先と様式を選んで申請し、進捗カードを返す */
async function applyCertificate(
  page: Page,
  municipality: string,
  formType: string,
) {
  await page.goto("/");
  await page
    .getByPlaceholder("やりたい申請を入力してください")
    .fill("就労証明書がほしい");
  await page.getByTestId("copilot-send-button").click();
  const form = page.getByTestId("application-form").first();
  await expect(form.getByRole("button", { name: "入力完了" })).toBeEnabled();
  await form
    .getByLabel("用途", { exact: true })
    .selectOption("保育所の入所申込");
  await form.getByLabel("提出先の自治体").fill(municipality);
  await form.getByLabel("様式").selectOption(formType);
  await form.getByLabel("必要な日").fill("2026-12-20");
  await form.getByRole("button", { name: "入力完了" }).click();
  await page
    .getByTestId("application-confirmation")
    .getByRole("button", { name: "この内容で申請する" })
    .click();
  return page.getByTestId("certificate-progress");
}

test("就労証明書ができたとき、進捗カードのリンクから PDF をダウンロードできること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  const progress = await applyCertificate(page, "横浜市", "自治体共通の様式");
  const link = progress.getByRole("link", {
    name: "就労証明書（PDF）をダウンロード",
  });
  await expect(link).toBeVisible();

  // ---------------------
  // Act
  // ---------------------
  const response = await page.request.get(
    (await link.getAttribute("href")) ?? "",
  );

  // ---------------------
  // Assert
  // ---------------------
  expect(response.status()).toBe(200);
  expect(response.headers()["content-type"]).toBe("application/pdf");
  const pdf = await response.body();
  expect(pdf.subarray(0, 5).toString()).toBe("%PDF-");
  // ダミーの様式は、見た目のチェックに通る（注意が出ない）
  await expect(progress.getByRole("status")).toHaveCount(0);
});

test("ダミーの自治体サイトにない様式を選んだとき、「様式を探す」が失敗になり、理由が出ること", async ({
  page,
}) => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const progress = await applyCertificate(page, "川崎市", "自治体独自の様式");

  // ---------------------
  // Assert
  // ---------------------
  await expect(progress.getByRole("alert")).toContainText(
    "川崎市の自治体独自の様式は見つかりませんでした",
  );
  await expect(progress.locator('[data-status="failed"]')).toHaveText(
    /様式を探す/,
  );
  await expect(
    page.getByTestId("copilot-assistant-message").last(),
  ).toContainText("就労証明書を作成できませんでした。");
});
