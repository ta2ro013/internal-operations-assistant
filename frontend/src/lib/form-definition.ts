import { z } from "zod";

export const formFieldSchema = z.object({
  name: z.string(),
  label: z.string(),
  type: z.enum(["text", "date", "number", "select"]),
  required: z.boolean(),
  options: z.array(z.string()).nullish(),
  default: z.union([z.string(), z.number()]).nullish(),
  /** 送った値の誤りの内容。申請 API が受け付けなかったときだけある */
  error: z.string().nullish(),
});

/** 申請フォームの項目定義。エージェントの get_application_form が返す JSON と同じ形 */
export const formDefinitionSchema = z.object({
  application_id: z.string(),
  title: z.string(),
  fields: z.array(formFieldSchema),
});

export type FormField = z.infer<typeof formFieldSchema>;
export type FormDefinition = z.infer<typeof formDefinitionSchema>;

const submittedValuesSchema = z.record(
  z.string(),
  z.union([z.string(), z.number()]),
);

/**
 * 送った入力値（ツールの結果の JSON）を、項目定義の初期値に入れる。読めなければ項目定義のまま返す。
 * 送り直した値は前の誤りとは関係がないので、誤りの内容は消す
 */
export function withSubmittedValues(
  definition: FormDefinition,
  result: string,
): FormDefinition {
  let values: Record<string, string | number>;
  try {
    values = submittedValuesSchema.parse(JSON.parse(result));
  } catch {
    return definition;
  }
  return {
    ...definition,
    fields: definition.fields.map(({ error: _error, ...field }) => ({
      ...field,
      default: values[field.name] ?? field.default,
    })),
  };
}
