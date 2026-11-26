import type { Message } from "@ag-ui/client";
import { expect, it } from "vitest";
import { choicesSchema, hasUserMessageAfterToolCall } from "@/lib/choices";

it("ボタンの文字と送る文があるとき、選択肢として読めること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const args = {
    choices: [
      {
        label: "住所変更届を申請する",
        message: "住所変更届を申請したい",
        description: "引っ越したときの届け出",
      },
      { label: "就労証明書を申請する", message: "就労証明書を申請したい" },
    ],
  };

  // ---------------------
  // Act
  // ---------------------
  const result = choicesSchema.safeParse(args);

  // ---------------------
  // Assert
  // ---------------------
  expect(result.success).toBe(true);
});

it.each([
  ["選択肢が空", { choices: [] }],
  ["送る文がない", { choices: [{ label: "住所変更届を申請する" }] }],
  ["ボタンの文字がない", { choices: [{ message: "住所変更届を申請したい" }] }],
  ["choices がない", {}],
])("%sとき、選択肢として読めないこと", (_case, args) => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const result = choicesSchema.safeParse(args);

  // ---------------------
  // Assert
  // ---------------------
  expect(result.success).toBe(false);
});

const toolCallMessage: Message = {
  id: "assistant-1",
  role: "assistant",
  content: "どれにしますか？",
  toolCalls: [
    {
      id: "call-1",
      type: "function",
      function: { name: "show_choices", arguments: "{}" },
    },
  ],
};
const toolResultMessage: Message = {
  id: "tool-1",
  role: "tool",
  toolCallId: "call-1",
  content: "選択肢を表示しました。",
};
const userMessage = (id: string): Message => ({
  id,
  role: "user",
  content: "住所変更届を申請したい",
});

it("ツールの呼び出しより後に社員の発言があるとき、true を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const messages = [
    userMessage("user-1"),
    toolCallMessage,
    toolResultMessage,
    userMessage("user-2"),
  ];

  // ---------------------
  // Act
  // ---------------------
  const result = hasUserMessageAfterToolCall(messages, "call-1");

  // ---------------------
  // Assert
  // ---------------------
  expect(result).toBe(true);
});

it("ツールの呼び出しより後に社員の発言がないとき、false を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const messages = [userMessage("user-1"), toolCallMessage, toolResultMessage];

  // ---------------------
  // Act
  // ---------------------
  const result = hasUserMessageAfterToolCall(messages, "call-1");

  // ---------------------
  // Assert
  // ---------------------
  expect(result).toBe(false);
});

it("そのツールの呼び出しが会話にないとき、false を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const messages = [userMessage("user-1"), toolCallMessage];

  // ---------------------
  // Act
  // ---------------------
  const result = hasUserMessageAfterToolCall(messages, "call-unknown");

  // ---------------------
  // Assert
  // ---------------------
  expect(result).toBe(false);
});
