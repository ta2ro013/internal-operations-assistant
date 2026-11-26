import type { UseInterruptConfig } from "@copilotkit/react-core/v2";
import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { SubmitConfirmation } from "@/app/submit-confirmation";
import { rememberFormDefinition } from "@/lib/form-labels";

const { useInterrupt } = vi.hoisted(() => ({ useInterrupt: vi.fn() }));

vi.mock("@copilotkit/react-core/v2", () => ({ useInterrupt }));

/** 承認要求を扱う設定を登録させて取り出す */
function registeredConfig(): UseInterruptConfig {
  useInterrupt.mockClear();
  render(<SubmitConfirmation />);
  return useInterrupt.mock.calls[0][0];
}

function approvalRequest(name: string, args: unknown) {
  return {
    id: "af-call-1",
    reason: "tool_call",
    metadata: {
      agent_framework: {
        function_call: { call_id: "call-1", name, arguments: args },
      },
    },
  };
}

const validRequest = approvalRequest("submit_application", {
  application_id: "certificate",
  values: { municipality: "横浜市" },
});
const malformedRequest = approvalRequest("submit_application", {
  application_id: "certificate",
  values: { municipality: null },
});

/** 就労証明書のフォームを表示したことにする */
function rememberCertificateForm() {
  rememberFormDefinition({
    application_id: "certificate",
    title: "就労証明書の交付申請",
    fields: [
      {
        name: "municipality",
        label: "提出先の自治体",
        type: "text",
        required: true,
      },
      { name: "copies", label: "部数", type: "number", required: false },
    ],
  });
}

/** CopilotKit が承認要求を描くときの props を作る */
function renderApproval(interrupt: unknown) {
  const { render: renderInterrupt } = registeredConfig();
  const resolve = vi.fn(async () => {});
  const props = {
    interrupt,
    interrupts: [interrupt],
    event: { name: "on_interrupt", value: interrupt },
    result: null,
    resolve,
    cancel: vi.fn(async () => {}),
  } as unknown as Parameters<typeof renderInterrupt>[0];
  render(renderInterrupt(props));
  return { resolve };
}

it.each([
  ["正しい形の申請送信の承認要求", true, validRequest],
  ["形の崩れた申請送信の承認要求", true, malformedRequest],
  ["ほかのツールの承認要求", false, approvalRequest("delete_application", {})],
])("%sのとき、扱うかどうかが %s になること", (_, expected, interrupt) => {
  // ---------------------
  // Arrange
  // ---------------------
  const { enabled } = registeredConfig();

  // ---------------------
  // Act
  // ---------------------
  const isEnabled = enabled?.({ name: "on_interrupt", value: interrupt });

  // ---------------------
  // Assert
  // ---------------------
  expect(isEnabled).toBe(expected);
});

it("正しい承認要求で「この内容で申請する」を押したとき、表示名付きの確認画面から承認を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  rememberFormDefinition({
    application_id: "certificate",
    title: "就労証明書の交付申請",
    fields: [
      {
        name: "municipality",
        label: "提出先の自治体",
        type: "text",
        required: true,
      },
    ],
  });
  const { resolve } = renderApproval(validRequest);

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(screen.getByRole("button", { name: "この内容で申請する" }));

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("提出先の自治体")).toBeDefined();
  expect(resolve).toHaveBeenCalledWith({ approved: true });
});

it("正しい承認要求で「修正する」を押したとき、却下を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  rememberCertificateForm();
  const { resolve } = renderApproval(validRequest);

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(screen.getByRole("button", { name: "修正する" }));

  // ---------------------
  // Assert
  // ---------------------
  expect(resolve).toHaveBeenCalledWith({ approved: false });
});

it("形の崩れた承認要求のとき、読み取れなかったことを出し、「修正する」で却下を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { resolve } = renderApproval(malformedRequest);

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(screen.getByRole("button", { name: "修正する" }));

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("申請内容を読み取れませんでした。")).toBeDefined();
  expect(
    screen.queryByRole("button", { name: "この内容で申請する" }),
  ).toBeNull();
  expect(resolve).toHaveBeenCalledWith({ approved: false });
});

it("フォームを表示していない申請の種類の承認要求のとき、読み取れなかったことを出し、承認できないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const unknownRequest = approvalRequest("submit_application", {
    application_id: "made_up",
    values: { municipality: "横浜市" },
  });

  // ---------------------
  // Act
  // ---------------------
  renderApproval(unknownRequest);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("申請内容を読み取れませんでした。")).toBeDefined();
  expect(
    screen.queryByRole("button", { name: "この内容で申請する" }),
  ).toBeNull();
});

it("入力値の順がフォームと違う承認要求のとき、確認画面の項目がフォームの順に並ぶこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  rememberCertificateForm();
  const request = approvalRequest("submit_application", {
    application_id: "certificate",
    values: { copies: 2, municipality: "横浜市" },
  });

  // ---------------------
  // Act
  // ---------------------
  renderApproval(request);

  // ---------------------
  // Assert
  // ---------------------
  const labels = screen
    .getByTestId("application-confirmation")
    .querySelectorAll("dt");
  expect([...labels].map((label) => label.textContent)).toEqual([
    "提出先の自治体",
    "部数",
  ]);
});
