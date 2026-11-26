import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Home from "@/app/page";

const { useHumanInTheLoop, useInterrupt, useFrontendTool } = vi.hoisted(() => ({
  useHumanInTheLoop: vi.fn(),
  useInterrupt: vi.fn(),
  useFrontendTool: vi.fn(),
}));

// CopilotChat などは Copilot Runtime とのつながりが必要なので、偽物に差し替える
vi.mock("@copilotkit/react-core/v2", () => ({
  useHumanInTheLoop,
  useInterrupt,
  useFrontendTool,
  CopilotChat: ({
    agentId,
    labels,
  }: {
    agentId?: string;
    labels?: { welcomeMessageText?: string };
  }) => (
    <div
      data-testid="copilot-chat"
      data-agent-id={agentId}
      data-welcome-message={labels?.welcomeMessageText}
    />
  ),
}));

it("初期ページを描画したとき、見出しが表示されること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const expectedHeading = "事務アシスタント";

  // ---------------------
  // Act
  // ---------------------
  render(<Home />);

  // ---------------------
  // Assert
  // ---------------------
  expect(
    screen.getByRole("heading", { level: 1, name: expectedHeading }),
  ).toBeDefined();
});

it("初期ページを描画したとき、事務アシスタントのチャットが表示されること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const expectedAgentId = "assistant";

  // ---------------------
  // Act
  // ---------------------
  render(<Home />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByTestId("copilot-chat").getAttribute("data-agent-id")).toBe(
    expectedAgentId,
  );
});

it("初期ページを描画したとき、申請フォームを出すツールが事務アシスタントに登録されること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  useHumanInTheLoop.mockClear();

  // ---------------------
  // Act
  // ---------------------
  render(<Home />);

  // ---------------------
  // Assert
  // ---------------------
  expect(useHumanInTheLoop).toHaveBeenCalledWith(
    expect.objectContaining({
      name: "show_application_form",
      agentId: "assistant",
    }),
  );
});

it("初期ページを描画したとき、選択肢のボタンを出すツールが事務アシスタントに登録されること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  useFrontendTool.mockClear();

  // ---------------------
  // Act
  // ---------------------
  render(<Home />);

  // ---------------------
  // Assert
  // ---------------------
  expect(useFrontendTool).toHaveBeenCalledWith(
    expect.objectContaining({ name: "show_choices", agentId: "assistant" }),
  );
});

it("初期ページを描画したとき、申請の確認画面が事務アシスタントの承認要求に登録されること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  useInterrupt.mockClear();

  // ---------------------
  // Act
  // ---------------------
  render(<Home />);

  // ---------------------
  // Assert
  // ---------------------
  expect(useInterrupt).toHaveBeenCalledWith(
    expect.objectContaining({ agentId: "assistant" }),
  );
});

it("初期ページを描画したとき、チャットに日本語の案内文が渡されること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const expectedWelcome = "社内の手続きやルールでお困りですか？";

  // ---------------------
  // Act
  // ---------------------
  render(<Home />);

  // ---------------------
  // Assert
  // ---------------------
  expect(
    screen.getByTestId("copilot-chat").getAttribute("data-welcome-message"),
  ).toBe(expectedWelcome);
});
