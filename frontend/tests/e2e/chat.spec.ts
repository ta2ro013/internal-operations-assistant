import { expect, type Page, test } from "@playwright/test";

async function send(page: Page, text: string) {
  await page.getByPlaceholder("やりたい申請を入力してください").fill(text);
  await page.getByTestId("copilot-send-button").click();
}

test("チャットに「こんにちは」と送ったとき、受け取ったことを伝える返事が表示されること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  await page.goto("/");

  // ---------------------
  // Act
  // ---------------------
  await send(page, "こんにちは");

  // ---------------------
  // Assert
  // ---------------------
  await expect(
    page.getByTestId("copilot-assistant-message").last(),
  ).toContainText("「こんにちは」を受け取りました。");
});

test("続けて2つ目を送ったとき、最後の返事が2つ目の発言に対するものになること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  await page.goto("/");
  await send(page, "こんにちは");
  await expect(
    page.getByTestId("copilot-assistant-message").last(),
  ).toContainText("「こんにちは」を受け取りました。");

  // ---------------------
  // Act
  // ---------------------
  await send(page, "2つ目です");

  // ---------------------
  // Assert
  // ---------------------
  await expect(page.getByTestId("copilot-assistant-message")).toHaveCount(2);
  await expect(
    page.getByTestId("copilot-assistant-message").last(),
  ).toContainText("「2つ目です」を受け取りました。");
});

test("チャットに書いて Enter キーを押したとき、送信されて返事が表示されること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  await page.goto("/");

  // ---------------------
  // Act
  // ---------------------
  await page
    .getByPlaceholder("やりたい申請を入力してください")
    .fill("こんにちは");
  await page.getByPlaceholder("やりたい申請を入力してください").press("Enter");

  // ---------------------
  // Assert
  // ---------------------
  await expect(
    page.getByTestId("copilot-assistant-message").last(),
  ).toContainText("「こんにちは」を受け取りました。");
});
