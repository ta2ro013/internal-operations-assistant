"use client";

import {
  type ReactFrontendTool,
  ToolCallStatus,
  useAgent,
  useCopilotKit,
  useFrontendTool,
} from "@copilotkit/react-core/v2";
import type { ComponentProps } from "react";
import { ChoiceButtons } from "@/components/choice-buttons";
import {
  type Choices,
  choicesSchema,
  hasUserMessageAfterToolCall,
} from "@/lib/choices";

const AGENT_ID = "assistant";

type RenderProps = ComponentProps<
  NonNullable<ReactFrontendTool<Choices>["render"]>
>;

// 描画のたびに別の部品として作り直されて押した状態が消えないよう、モジュールの中で1度だけ定義する
function ChoicesToolCall({ args, status, toolCallId }: RenderProps) {
  const { agent } = useAgent({ agentId: AGENT_ID });
  const { copilotkit } = useCopilotKit();

  if (status === ToolCallStatus.InProgress) {
    return null;
  }
  const choices = choicesSchema.safeParse(args).data;
  if (choices === undefined) {
    return (
      <p role="alert" className="text-sm text-red-600">
        選択肢を表示できませんでした。
      </p>
    );
  }
  // 押したあとに会話が進んでいれば、描き直したあとも押せないようにする
  const isDisabled =
    status !== ToolCallStatus.Complete ||
    agent.isRunning ||
    hasUserMessageAfterToolCall(agent.messages, toolCallId);

  function sendMessage(message: string) {
    agent.addMessage({
      id: crypto.randomUUID(),
      role: "user",
      content: message,
    });
    copilotkit.runAgent({ agent }).catch((error: unknown) => {
      console.error("選択肢のメッセージを送れませんでした", error);
    });
  }

  return (
    <ChoiceButtons
      choices={choices.choices}
      disabled={isDisabled}
      onChoose={sendMessage}
    />
  );
}

export function ChoicesTool() {
  useFrontendTool({
    name: "show_choices",
    agentId: AGENT_ID,
    description:
      "選択肢をボタンにしてチャットに表示する。社員がボタンを押すと、その選択肢の message が社員の発言として届く",
    parameters: choicesSchema,
    // ボタンを出したら、社員が押すまでエージェントの番は終わり
    followUp: false,
    handler: async () =>
      "選択肢を表示しました。社員がボタンを押すと、その選択肢の message が社員の発言として届きます。",
    render: ChoicesToolCall,
  });
  return null;
}
