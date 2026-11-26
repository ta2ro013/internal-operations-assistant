"use client";

import {
  type ReactHumanInTheLoop,
  ToolCallStatus,
  useHumanInTheLoop,
} from "@copilotkit/react-core/v2";
import { type ComponentProps, useEffect } from "react";
import { ApplicationForm, FormPreparing } from "@/components/application-form";
import {
  type FormDefinition,
  formDefinitionSchema,
  withSubmittedValues,
} from "@/lib/form-definition";
import { rememberFormDefinition } from "@/lib/form-labels";

type RenderProps = ComponentProps<
  ReactHumanInTheLoop<FormDefinition>["render"]
>;

// 描画のたびに別の部品として作り直されて入力が消えないよう、モジュールの中で1度だけ定義する
function ApplicationFormToolCall({
  args,
  status,
  result,
  respond,
}: RenderProps) {
  const definition =
    status === ToolCallStatus.InProgress
      ? undefined
      : formDefinitionSchema.safeParse(args).data;
  // 引数が届き終わったのに項目定義として読めないときは、エラーを返してエージェントを止めない
  const isInvalid =
    status === ToolCallStatus.Executing && definition === undefined;

  useEffect(() => {
    if (definition !== undefined) {
      // 確認画面で項目の表示名を出せるように覚えておく
      rememberFormDefinition(definition);
    }
  }, [definition]);

  useEffect(() => {
    if (isInvalid) {
      respond?.({ error: "申請フォームの項目定義を読み取れませんでした。" });
    }
  }, [isInvalid, respond]);

  // 届いている途中の初期値でフォームを組むと、入力欄に途中の文字が残るので、届き終わるまで待つ
  if (status === ToolCallStatus.InProgress) {
    return <FormPreparing />;
  }
  if (isInvalid) {
    return (
      <p role="alert" className="text-sm text-red-600">
        フォームを表示できませんでした。
      </p>
    );
  }
  // 送ったあとは作り直されて入力が消えるので、送った値（ツールの結果）を入れて描く
  const shownDefinition =
    status === ToolCallStatus.Complete && definition !== undefined
      ? withSubmittedValues(definition, result)
      : args;
  return (
    <ApplicationForm
      definition={shownDefinition}
      // 送ったあとに、もう一度送れないようにする
      disabled={status !== ToolCallStatus.Executing}
      onSubmit={(values) => respond?.(values)}
    />
  );
}

export function ApplicationFormTool() {
  useHumanInTheLoop({
    name: "show_application_form",
    agentId: "assistant",
    description: "申請フォームをチャットに表示し、社員が入力した値を返す",
    parameters: formDefinitionSchema,
    render: ApplicationFormToolCall,
  });
  return null;
}
