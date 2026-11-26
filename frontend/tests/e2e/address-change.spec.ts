import { expect, type Page, test } from "@playwright/test";

async function askAddressChange(page: Page) {
  await page.goto("/");
  await page
    .getByPlaceholder("やりたい申請を入力してください")
    .fill("引っ越したので住所を変えたい");
  await page.getByTestId("copilot-send-button").click();
  const form = page.getByTestId("application-form").first();
  await expect(form.getByRole("button", { name: "入力完了" })).toBeEnabled();
  return form;
}

test("「引っ越したので住所を変えたい」と送ったとき、氏名が入った住所変更届のフォームが出ること", async ({
  page,
}) => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const form = await askAddressChange(page);

  // ---------------------
  // Assert
  // ---------------------
  await expect(form.getByRole("heading", { name: "住所変更届" })).toBeVisible();
  await expect(form.getByLabel("氏名")).toHaveValue("山田 花子");
});

test("住所変更届に入力して確認画面で申請したとき、受付番号が返ってくること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  const form = await askAddressChange(page);
  await form.getByLabel("新しい住所").fill("神奈川県横浜市中区1-2-3");
  await form.getByLabel("引っ越した日").fill("2026-11-01");
  await form.getByRole("button", { name: "入力完了" }).click();
  const confirmation = page.getByTestId("application-confirmation");
  await expect(confirmation).toContainText("新しい住所");

  // ---------------------
  // Act
  // ---------------------
  await confirmation
    .getByRole("button", { name: "この内容で申請する" })
    .click();

  // ---------------------
  // Assert
  // ---------------------
  await expect(
    page.getByTestId("copilot-assistant-message").last(),
  ).toContainText("申請を受け付けました。受付番号:");
});
