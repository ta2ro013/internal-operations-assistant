import type { FormDefinition } from "@/lib/form-definition";

// 申請の種類ごとの、最後に表示したフォームの項目定義。確認画面で表示名と並び順を引くために覚えておく
const definitions = new Map<string, FormDefinition>();

export function rememberFormDefinition(definition: FormDefinition): void {
  definitions.set(definition.application_id, definition);
}

/** その申請の種類のフォームを表示したことがあるか */
export function hasFormDefinition(applicationId: string): boolean {
  return definitions.has(applicationId);
}

/** 項目の表示名を返す。分からなければ項目名をそのまま返す */
export function labelFor(applicationId: string, name: string): string {
  const field = definitions
    .get(applicationId)
    ?.fields.find((candidate) => candidate.name === name);
  return field?.label ?? name;
}

export type ConfirmationItem = { label: string; value: string | number };

/** 確認画面に出す項目を、フォームの項目の順に表示名付きで返す。フォームにない項目は後ろに置く */
export function confirmationItems(
  applicationId: string,
  values: Record<string, string | number>,
): ConfirmationItem[] {
  const fieldNames =
    definitions.get(applicationId)?.fields.map((field) => field.name) ?? [];
  const names = [
    ...fieldNames.filter((name) => name in values),
    ...Object.keys(values).filter((name) => !fieldNames.includes(name)),
  ];
  return names.map((name) => ({
    label: labelFor(applicationId, name),
    value: values[name],
  }));
}
