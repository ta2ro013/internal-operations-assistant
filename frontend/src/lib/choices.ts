import type { Message } from "@ag-ui/client";
import { z } from "zod";

export const choiceSchema = z.object({
  /** ボタンに出す文字 */
  label: z.string().min(1),
  /** 押したときに社員の発言として送る文 */
  message: z.string().min(1),
  /** ボタンの下に出す短い説明 */
  description: z.string().nullish(),
});

/** エージェントが show_choices に渡す選択肢 */
export const choicesSchema = z.object({
  choices: z.array(choiceSchema).min(1),
});

export type Choice = z.infer<typeof choiceSchema>;
export type Choices = z.infer<typeof choicesSchema>;

/** そのツールの呼び出しより後に、社員の発言があるか。呼び出しが会話になければ false を返す */
export function hasUserMessageAfterToolCall(
  messages: Message[],
  toolCallId: string,
): boolean {
  const index = messages.findIndex(
    (message) =>
      message.role === "assistant" &&
      (message.toolCalls ?? []).some((toolCall) => toolCall.id === toolCallId),
  );
  if (index === -1) {
    return false;
  }
  return messages.slice(index + 1).some((message) => message.role === "user");
}
