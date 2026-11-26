import { expect, test } from "@playwright/test";

test("初期ページを開いたとき、見出しが表示されること", async ({ page }) => {
  // ---------------------
  // Arrange
  // ---------------------
  const expectedHeading = "事務アシスタント";

  // ---------------------
  // Act
  // ---------------------
  await page.goto("/");

  // ---------------------
  // Assert
  // ---------------------
  await expect(
    page.getByRole("heading", { level: 1, name: expectedHeading }),
  ).toBeVisible();
});

test("初期ページを開いたとき、チャットの入力欄が画面の縦方向の中ほどに表示されること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  await page.setViewportSize({ width: 1280, height: 800 });

  // ---------------------
  // Act
  // ---------------------
  await page.goto("/");
  const box = await page
    .getByPlaceholder("やりたい申請を入力してください")
    .boundingBox();

  // ---------------------
  // Assert
  // ---------------------
  const centerY = (box?.y ?? 0) + (box?.height ?? 0) / 2;
  expect(centerY).toBeGreaterThan(800 * 0.35);
  expect(centerY).toBeLessThan(800 * 0.65);
});

test("初期ページを開いたとき、チャットの案内が日本語で表示されること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  const expectedWelcome = "社内の手続きやルールでお困りですか？";

  // ---------------------
  // Act
  // ---------------------
  await page.goto("/");

  // ---------------------
  // Assert
  // ---------------------
  await expect(page.getByText(expectedWelcome)).toBeVisible();
});
