import type { Message } from "@ag-ui/client";
import type { ReactFrontendTool } from "@copilotkit/react-core/v2";
import { fireEvent, render, screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { beforeEach, expect, it, vi } from "vitest";
import { ChoicesTool } from "@/app/choices-tool";
import type { Choices } from "@/lib/choices";

type Tool = ReactFrontendTool<Choices>;
type Render = NonNullable<Tool["render"]>;

const { useFrontendTool, useAgent, useCopilotKit, agent, copilotkit } =
  vi.hoisted(() => {
    const agent = {
      isRunning: false,
      messages: [] as unknown[],
      addMessage: vi.fn(),
    };
    const copilotkit = { runAgent: vi.fn(async () => {}) };
    return {
      useFrontendTool: vi.fn(),
      useAgent: vi.fn(() => ({ agent })),
      useCopilotKit: vi.fn(() => ({ copilotkit })),
      agent,
      copilotkit,
    };
  });

vi.mock("@copilotkit/react-core/v2", () => ({
  useFrontendTool,
  useAgent,
  useCopilotKit,
  ToolCallStatus: {
    InProgress: "inProgress",
    Executing: "executing",
    Complete: "complete",
  },
}));

beforeEach(() => {
  agent.isRunning = false;
  agent.messages = [];
  agent.addMessage.mockClear();
  copilotkit.runAgent.mockClear();
});

/** ツールを登録させ、登録した中身を取り出す */
function registeredTool(): Tool {
  useFrontendTool.mockClear();
  render(<ChoicesTool />);
  return useFrontendTool.mock.calls[0][0];
}

/** CopilotKit がツールの呼び出しを描くときの props を作る。状態は偽物の文字列なので、型だけ合わせる */
function toolCallProps(
  status: "inProgress" | "executing" | "complete",
  args: unknown,
): ComponentProps<Render> {
  return {
    name: "show_choices",
    toolCallId: "call-1",
    status,
    args,
    result: status === "complete" ? "選択肢を表示しました。" : undefined,
  } as unknown as ComponentProps<Render>;
}

const args = {
  choices: [
    { label: "住所変更届を申請する", message: "住所変更届を申請したい" },
    { label: "就労証明書を申請する", message: "就労証明書を申請したい" },
  ],
};

const addressButton = () =>
  screen.getByRole("button", { name: /住所変更届を申請する/ });

function renderToolCall(
  status: "inProgress" | "executing" | "complete",
  toolArgs: unknown = args,
) {
  const Render = registeredTool().render as Render;
  render(<Render {...toolCallProps(status, toolArgs)} />);
}

it("登録したとき、事務アシスタント用の show_choices として、結果のあとにエージェントを動かさずに登録すること", () => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const tool = registeredTool();

  // ---------------------
  // Assert
  // ---------------------
  expect(tool.name).toBe("show_choices");
  expect(tool.agentId).toBe("assistant");
  expect(tool.followUp).toBe(false);
});

it("ツールが呼ばれたとき、選択肢を表示したことを結果として返すこと", async () => {
  // ---------------------
  // Arrange
  // ---------------------
  const tool = registeredTool();

  // ---------------------
  // Act
  // ---------------------
  const result = await tool.handler?.(args, {} as never);

  // ---------------------
  // Assert
  // ---------------------
  expect(result).toBe(
    "選択肢を表示しました。社員がボタンを押すと、その選択肢の message が社員の発言として届きます。",
  );
});

it("ボタンを押したとき、送る文を社員の発言として足し、エージェントを動かすこと", async () => {
  // ---------------------
  // Arrange
  // ---------------------
  renderToolCall("complete");

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(addressButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(agent.addMessage).toHaveBeenCalledWith(
    expect.objectContaining({
      role: "user",
      content: "住所変更届を申請したい",
    }),
  );
  await vi.waitFor(() =>
    expect(copilotkit.runAgent).toHaveBeenCalledWith({ agent }),
  );
});

it("引数が届いている途中のとき、ボタンを出さないこと", () => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  renderToolCall("inProgress", { choices: [{ label: "住所" }] });

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.queryAllByRole("button")).toHaveLength(0);
});

it("引数が選択肢として読めないとき、表示できなかったことを出すこと", () => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  renderToolCall("complete", { choices: [] });

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("選択肢を表示できませんでした。")).toBeDefined();
  expect(screen.queryAllByRole("button")).toHaveLength(0);
});

it("エージェントが動いている間、ボタンを押せないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  agent.isRunning = true;

  // ---------------------
  // Act
  // ---------------------
  renderToolCall("complete");

  // ---------------------
  // Assert
  // ---------------------
  expect(addressButton()).toHaveProperty("disabled", true);
});

it("ボタンより後に社員の発言があるとき、ボタンを押せないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const messages: Message[] = [
    {
      id: "assistant-1",
      role: "assistant",
      toolCalls: [
        {
          id: "call-1",
          type: "function",
          function: { name: "show_choices", arguments: "{}" },
        },
      ],
    },
    { id: "user-2", role: "user", content: "やっぱりやめます" },
  ];
  agent.messages = messages;

  // ---------------------
  // Act
  // ---------------------
  renderToolCall("complete");

  // ---------------------
  // Assert
  // ---------------------
  expect(addressButton()).toHaveProperty("disabled", true);
});
