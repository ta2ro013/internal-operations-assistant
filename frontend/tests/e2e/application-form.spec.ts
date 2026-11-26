import { expect, type Page, test } from "@playwright/test";

async function askCertificate(page: Page) {
  await page.goto("/");
  await page
    .getByPlaceholder("やりたい申請を入力してください")
    .fill("就労証明書がほしい");
  await page.getByTestId("copilot-send-button").click();
  const form = page.getByTestId("application-form").first();
  await expect(form.getByRole("button", { name: "入力完了" })).toBeEnabled();
  return form;
}

test("「就労証明書がほしい」と送ったとき、氏名と入社日が入った交付申請のフォームが出ること", async ({
  page,
}) => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const form = await askCertificate(page);

  // ---------------------
  // Assert
  // ---------------------
  await expect(
    form.getByRole("heading", { name: "就労証明書の交付申請" }),
  ).toBeVisible();
  await expect(form.getByLabel("氏名", { exact: true })).toHaveValue(
    "山田 花子",
  );
  await expect(form.getByLabel("入社日")).toHaveValue("2023-04-01");
});

/** フォームに必須の項目を入れて送り、確認画面を返す。部数を渡したら部数も入れる */
async function fillAndSend(page: Page, copies?: string) {
  const form = await askCertificate(page);
  if (copies !== undefined) {
    await form.getByLabel("部数").fill(copies);
  }
  await form
    .getByLabel("用途", { exact: true })
    .selectOption("保育所の入所申込");
  await form.getByLabel("提出先の自治体").fill("横浜市");
  await form.getByLabel("様式").selectOption("自治体共通の様式");
  await form.getByLabel("必要な日").fill("2026-12-20");
  await form.getByRole("button", { name: "入力完了" }).click();
  return page.getByTestId("application-confirmation");
}

test("フォームに入力して「入力完了」を押したとき、入力値を表示名付きで並べた確認画面が出ること", async ({
  page,
}) => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const confirmation = await fillAndSend(page);

  // ---------------------
  // Assert
  // ---------------------
  await expect(
    confirmation.getByRole("heading", { name: "申請内容の確認" }),
  ).toBeVisible();
  await expect(confirmation).toContainText("提出先の自治体");
  await expect(confirmation).toContainText("横浜市");
});

test("確認画面で「この内容で申請する」を押したとき、就労証明書の作成の進捗カードが出て、すべての手順が済みになること", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  const confirmation = await fillAndSend(page);

  // ---------------------
  // Act
  // ---------------------
  await confirmation
    .getByRole("button", { name: "この内容で申請する" })
    .click();

  // ---------------------
  // Assert
  // ---------------------
  const progress = page.getByTestId("certificate-progress");
  await expect(progress.getByRole("listitem")).toHaveCount(6);
  await expect(progress.locator('[data-status="done"]')).toHaveCount(6);
  await expect(
    progress.getByRole("link", { name: "就労証明書（PDF）をダウンロード" }),
  ).toBeVisible();
  await expect(
    page.getByTestId("copilot-assistant-message").last(),
  ).toContainText("就労証明書を作成しました。");
});

test("確認画面で「修正する」を押したとき、入力値が入ったフォームが出直すこと", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  const confirmation = await fillAndSend(page);

  // ---------------------
  // Act
  // ---------------------
  await confirmation.getByRole("button", { name: "修正する" }).click();

  // ---------------------
  // Assert
  // ---------------------
  const revisedForm = page.getByTestId("application-form").nth(1);
  await expect(
    revisedForm.getByRole("button", { name: "入力完了" }),
  ).toBeEnabled();
  await expect(revisedForm.getByLabel("提出先の自治体")).toHaveValue("横浜市");
});

test("フォームを送ったあと、送ったフォームに入力した値が残っていること", async ({
  page,
}) => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const confirmation = await fillAndSend(page);
  await expect(confirmation).toBeVisible();

  // ---------------------
  // Assert
  // ---------------------
  const sentForm = page.getByTestId("application-form").first();
  await expect(sentForm.getByLabel("提出先の自治体")).toHaveValue("横浜市");
  await expect(
    sentForm.getByRole("button", { name: "入力完了" }),
  ).toBeDisabled();
});

test("上限を超える部数で申請したとき、送った値と誤りの内容が入ったフォームが出直すこと", async ({
  page,
}) => {
  // ---------------------
  // Arrange
  // ---------------------
  const confirmation = await fillAndSend(page, "6");

  // ---------------------
  // Act
  // ---------------------
  await confirmation
    .getByRole("button", { name: "この内容で申請する" })
    .click();

  // ---------------------
  // Assert
  // ---------------------
  const revisedForm = page.getByTestId("application-form").nth(1);
  await expect(
    revisedForm.getByRole("button", { name: "入力完了" }),
  ).toBeEnabled();
  await expect(revisedForm.getByLabel("部数")).toHaveValue("6");
  await expect(revisedForm.getByLabel("部数")).toHaveAccessibleDescription(
    "5 以下にしてください",
  );
  await expect(revisedForm.getByLabel("提出先の自治体")).toHaveValue("横浜市");
});
