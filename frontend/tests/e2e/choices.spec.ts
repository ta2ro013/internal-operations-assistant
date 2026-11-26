import { expect, test } from "@playwright/test";

test("申請の種類を聞いて出たボタンを押したとき、その申請のフォームが出て、ボタンは押せなくなること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  await page.goto("/");
  await page
    .getByPlaceholder("やりたい申請を入力してください")
    .fill("他にどんな申請がありますか？");
  await page.getByTestId("copilot-send-button").click();
  const choices = page.getByTestId("choice-buttons");
  const addressButton = choices.getByRole("button", {
    name: /住所変更届を申請する/,
  });
  await expect(addressButton).toBeEnabled();
  await expect(choices).toContainText("引っ越して住所が変わった");

  // ---------------------
  // Act
  // ---------------------
  await addressButton.click();

  // ---------------------
  // Assert
  // ---------------------
  const form = page.getByTestId("application-form").first();
  await expect(form.getByRole("heading", { name: "住所変更届" })).toBeVisible();
  await expect(addressButton).toBeDisabled();
  await expect(
    choices.getByRole("button", { name: /就労証明書の交付申請を申請する/ }),
  ).toBeDisabled();
});
