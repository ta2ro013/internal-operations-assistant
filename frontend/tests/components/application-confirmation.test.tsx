import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ApplicationConfirmation } from "@/components/application-confirmation";

const items = [
  { label: "提出先の自治体", value: "横浜市" },
  { label: "部数", value: 2 },
];

function renderConfirmation() {
  const onApprove = vi.fn();
  const onRevise = vi.fn();
  render(
    <ApplicationConfirmation
      items={items}
      onApprove={onApprove}
      onRevise={onRevise}
    />,
  );
  return { onApprove, onRevise };
}

const approveButton = () =>
  screen.getByRole("button", { name: "この内容で申請する" });
const reviseButton = () => screen.getByRole("button", { name: "修正する" });

it("入力値を渡したとき、見出しと各項目の表示名と値が出ること", () => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  renderConfirmation();

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByRole("heading", { name: "申請内容の確認" })).toBeDefined();
  expect(screen.getByText("提出先の自治体")).toBeDefined();
  expect(screen.getByText("横浜市")).toBeDefined();
  expect(screen.getByText("部数")).toBeDefined();
  expect(screen.getByText("2")).toBeDefined();
});

it("「この内容で申請する」を押したとき、承認が呼ばれ、修正は呼ばれないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { onApprove, onRevise } = renderConfirmation();

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(approveButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(onApprove).toHaveBeenCalledTimes(1);
  expect(onRevise).not.toHaveBeenCalled();
});

it("「修正する」を押したとき、修正が呼ばれ、承認は呼ばれないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { onApprove, onRevise } = renderConfirmation();

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(reviseButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(onRevise).toHaveBeenCalledTimes(1);
  expect(onApprove).not.toHaveBeenCalled();
});

it("どちらかのボタンを押したあと、両方のボタンが押せなくなること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { onApprove } = renderConfirmation();

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(approveButton());
  fireEvent.click(approveButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(onApprove).toHaveBeenCalledTimes(1);
  expect(approveButton()).toHaveProperty("disabled", true);
  expect(reviseButton()).toHaveProperty("disabled", true);
});
