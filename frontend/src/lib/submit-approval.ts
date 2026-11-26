import { z } from "zod";

/** Agent Framework が submit_application の承認を求めるときの interrupt の形 */
const submitApprovalSchema = z.object({
  metadata: z.object({
    agent_framework: z.object({
      function_call: z.object({
        name: z.literal("submit_application"),
        arguments: z.object({
          application_id: z.string(),
          values: z.record(z.string(), z.union([z.string(), z.number()])),
        }),
      }),
    }),
  }),
});

/** 申請送信の承認要求かどうかだけを見る形。引数の形は問わない */
const submitRequestSchema = z.object({
  metadata: z.object({
    agent_framework: z.object({
      function_call: z.object({ name: z.literal("submit_application") }),
    }),
  }),
});

/** interrupt が申請送信の承認要求か。引数の形が崩れていても true を返す */
export function isSubmitApprovalRequest(value: unknown): boolean {
  return submitRequestSchema.safeParse(value).success;
}

export type SubmitApproval = {
  applicationId: string;
  values: Record<string, string | number>;
};

/** interrupt が申請送信の承認要求なら、申請の種類の ID と入力値を取り出す */
export function parseSubmitApproval(
  value: unknown,
): SubmitApproval | undefined {
  const parsed = submitApprovalSchema.safeParse(value);
  if (!parsed.success) {
    return undefined;
  }
  const { application_id, values } =
    parsed.data.metadata.agent_framework.function_call.arguments;
  return { applicationId: application_id, values };
}
