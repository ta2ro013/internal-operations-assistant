import { z } from "zod";

/** 申請エージェントが流す、就労証明書の作成の進み具合（AG-UI のアクティビティ certificate_progress） */
export const certificateProgressSchema = z.object({
  steps: z.array(
    z.object({
      label: z.string(),
      status: z.enum(["pending", "running", "done", "failed"]),
      detail: z.string().nullable(),
    }),
  ),
  pdfUrl: z.string().nullable(),
  error: z.string().nullable(),
  // PDF の見た目に気になる点が残ったときの注意。古い形の進捗には入っていない
  warning: z.string().nullable().default(null),
});

export type CertificateProgress = z.infer<typeof certificateProgressSchema>;
