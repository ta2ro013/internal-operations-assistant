import type { ReactHumanInTheLoop } from "@copilotkit/react-core/v2";
import { render, screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { expect, it, vi } from "vitest";
import { ApplicationFormTool } from "@/app/application-form-tool";
import type { FormDefinition } from "@/lib/form-definition";
import { labelFor } from "@/lib/form-labels";

type Tool = ReactHumanInTheLoop<FormDefinition>;

const { useHumanInTheLoop } = vi.hoisted(() => ({
  useHumanInTheLoop: vi.fn(),
}));

vi.mock("@copilotkit/react-core/v2", () => ({
  useHumanInTheLoop,
  ToolCallStatus: {
    InProgress: "inProgress",
    Executing: "executing",
    Complete: "complete",
  },
}));

/** ツールを登録させ、CopilotKit がツールの呼び出しを描くときの部品を取り出す */
function registeredRender(): Tool["render"] {
  useHumanInTheLoop.mockClear();
  render(<ApplicationFormTool />);
  const tool: Tool = useHumanInTheLoop.mock.calls[0][0];
  return tool.render;
}

type RenderProps = ComponentProps<Tool["render"]>;

/** CopilotKit がツールの呼び出しを描くときの props を作る。状態は偽物の文字列なので、型だけ合わせる */
function toolCallProps(
  status: "inProgress" | "executing" | "complete",
  args: unknown,
  respond?: (result: unknown) => Promise<void>,
  result?: string,
): RenderProps {
  return {
    name: "show_application_form",
    description: "",
    toolCallId: "call-1",
    status,
    args,
    result,
    respond,
  } as unknown as RenderProps;
}

it("実行中に項目定義が読み取れないとき、表示できなかったことを出し、エラーを結果として返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const Render = registeredRender();
  const respond = vi.fn(async () => {});
  const args = { title: "Error: Function failed." };

  // ---------------------
  // Act
  // ---------------------
  render(<Render {...toolCallProps("executing", args, respond)} />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("フォームを表示できませんでした。")).toBeDefined();
  expect(respond).toHaveBeenCalledTimes(1);
  expect(respond).toHaveBeenCalledWith({
    error: "申請フォームの項目定義を読み取れませんでした。",
  });
});

it("実行中で項目定義が正しいとき、エラーを返さずにフォームを出すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const Render = registeredRender();
  const respond = vi.fn(async () => {});
  const args: FormDefinition = {
    application_id: "certificate",
    title: "就労証明書の交付申請",
    fields: [],
  };

  // ---------------------
  // Act
  // ---------------------
  render(<Render {...toolCallProps("executing", args, respond)} />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByRole("button", { name: "入力完了" })).toBeDefined();
  expect(respond).not.toHaveBeenCalled();
});

it("引数が届いている途中から届き終わったとき、届き終わった初期値がフォームに入ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const Render = registeredRender();
  const respond = vi.fn(async () => {});
  const definitionWithName = (name: string): FormDefinition => ({
    application_id: "certificate",
    title: "就労証明書の交付申請",
    fields: [
      {
        name: "name",
        label: "氏名",
        type: "text",
        required: true,
        default: name,
      },
    ],
  });
  const { rerender } = render(
    <Render {...toolCallProps("inProgress", definitionWithName("山"))} />,
  );

  // ---------------------
  // Act
  // ---------------------
  rerender(
    <Render
      {...toolCallProps("executing", definitionWithName("山田 花子"), respond)}
    />,
  );

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByLabelText<HTMLInputElement>("氏名").value).toBe(
    "山田 花子",
  );
});

it("実行中で項目定義が正しいとき、確認画面のために項目の表示名を覚えること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const Render = registeredRender();
  const args: FormDefinition = {
    application_id: "remembered",
    title: "覚える申請",
    fields: [
      {
        name: "municipality",
        label: "提出先の自治体",
        type: "text",
        required: true,
      },
    ],
  };

  // ---------------------
  // Act
  // ---------------------
  render(
    <Render
      {...toolCallProps(
        "executing",
        args,
        vi.fn(async () => {}),
      )}
    />,
  );

  // ---------------------
  // Assert
  // ---------------------
  expect(labelFor("remembered", "municipality")).toBe("提出先の自治体");
});

it("送信が終わったとき、ツールの結果の入力値がフォームに入ったまま、送信ボタンが押せないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const Render = registeredRender();
  const args: FormDefinition = {
    application_id: "certificate",
    title: "就労証明書の交付申請",
    fields: [
      {
        name: "municipality",
        label: "提出先の自治体",
        type: "text",
        required: true,
        default: null,
      },
    ],
  };
  const result = JSON.stringify({ municipality: "横浜市" });

  // ---------------------
  // Act
  // ---------------------
  render(<Render {...toolCallProps("complete", args, undefined, result)} />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByLabelText<HTMLInputElement>("提出先の自治体").value).toBe(
    "横浜市",
  );
  expect(screen.getByRole("button", { name: "入力完了" })).toHaveProperty(
    "disabled",
    true,
  );
});
