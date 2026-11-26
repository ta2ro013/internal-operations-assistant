import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ChoiceButtons } from "@/components/choice-buttons";

const choices = [
  {
    label: "住所変更届を申請する",
    message: "住所変更届を申請したい",
    description: "引っ越したときの届け出",
  },
  { label: "就労証明書を申請する", message: "就労証明書を申請したい" },
];

function renderButtons(disabled = false) {
  const onChoose = vi.fn();
  render(
    <ChoiceButtons choices={choices} disabled={disabled} onChoose={onChoose} />,
  );
  return { onChoose };
}

const addressButton = () =>
  screen.getByRole("button", { name: /住所変更届を申請する/ });
const certificateButton = () =>
  screen.getByRole("button", { name: /就労証明書を申請する/ });

it("選択肢を渡したとき、ボタンの文字と説明が出ること", () => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  renderButtons();

  // ---------------------
  // Assert
  // ---------------------
  expect(addressButton()).toBeDefined();
  expect(certificateButton()).toBeDefined();
  expect(screen.getByText("引っ越したときの届け出")).toBeDefined();
});

it("ボタンを押したとき、その選択肢の送る文を渡すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { onChoose } = renderButtons();

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(addressButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(onChoose).toHaveBeenCalledTimes(1);
  expect(onChoose).toHaveBeenCalledWith("住所変更届を申請したい");
});

it("1度押したとき、すべてのボタンが押せなくなり、もう一度押しても渡さないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { onChoose } = renderButtons();

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(addressButton());
  fireEvent.click(certificateButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(addressButton()).toHaveProperty("disabled", true);
  expect(certificateButton()).toHaveProperty("disabled", true);
  expect(onChoose).toHaveBeenCalledTimes(1);
});

it("押せない状態で渡したとき、すべてのボタンが押せないこと", () => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  renderButtons(true);

  // ---------------------
  // Assert
  // ---------------------
  expect(addressButton()).toHaveProperty("disabled", true);
  expect(certificateButton()).toHaveProperty("disabled", true);
});
