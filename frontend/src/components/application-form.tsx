"use client";

import { type ChangeEvent, type FormEvent, useId, useState } from "react";
import {
  type FormDefinition,
  type FormField,
  formDefinitionSchema,
} from "@/lib/form-definition";

type FormValues = Record<string, string | number>;

type ApplicationFormProps = {
  /** 項目定義。ツールの引数が届いている途中は、一部が欠けている */
  definition: Partial<FormDefinition>;
  disabled: boolean;
  onSubmit: (values: FormValues) => void;
};

export function ApplicationForm({
  definition,
  disabled,
  onSubmit,
}: ApplicationFormProps) {
  const parsed = formDefinitionSchema.safeParse(definition);
  if (!parsed.success) {
    return <FormPreparing />;
  }
  return (
    <FilledForm
      definition={parsed.data}
      disabled={disabled}
      onSubmit={onSubmit}
    />
  );
}

export function FormPreparing() {
  return (
    <div data-testid="application-form" className="text-sm text-gray-500">
      フォームを準備しています…
    </div>
  );
}

function FilledForm({
  definition,
  disabled,
  onSubmit,
}: {
  definition: FormDefinition;
  disabled: boolean;
  onSubmit: (values: FormValues) => void;
}) {
  const idPrefix = useId();
  // 入力完了を押したときに空だった必須項目の名前。入力された項目から外す
  const [missingNames, setMissingNames] = useState<string[]>([]);
  const hasMissingRequired = missingNames.length > 0;
  const hasSubmissionError = definition.fields.some((field) => field.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = collectValues(
      definition.fields,
      new FormData(event.currentTarget),
    );
    const missing = definition.fields
      .filter((field) => field.required && !(field.name in values))
      .map((field) => field.name);
    setMissingNames(missing);
    if (missing.length === 0) {
      onSubmit(values);
    }
  }

  function handleChange(event: ChangeEvent<HTMLFormElement>) {
    const { target } = event;
    const isField =
      target instanceof HTMLInputElement || target instanceof HTMLSelectElement;
    if (isField && target.value.trim() !== "") {
      setMissingNames((names) =>
        names.filter((missing) => missing !== target.name),
      );
    }
  }

  return (
    <form
      data-testid="application-form"
      noValidate
      onSubmit={handleSubmit}
      onChange={handleChange}
      className="my-2 rounded-lg border border-gray-300 p-4"
    >
      <h2 className="mb-3 font-bold">{definition.title}</h2>
      {hasSubmissionError && (
        <p role="alert" className="mb-3 text-sm text-red-600">
          入力内容に誤りがありました。赤字の項目を直してください。
        </p>
      )}
      <fieldset disabled={disabled} className="flex flex-col gap-3">
        {definition.fields.map((field) => (
          <FieldInput
            key={field.name}
            id={`${idPrefix}-${field.name}`}
            field={field}
            isMissing={missingNames.includes(field.name)}
          />
        ))}
        {hasMissingRequired && (
          <p role="alert" className="text-sm text-red-600">
            必須項目を入力してください
          </p>
        )}
        <button
          type="submit"
          disabled={disabled}
          className="self-start rounded bg-blue-600 px-4 py-2 text-white disabled:bg-gray-400"
        >
          入力完了
        </button>
      </fieldset>
    </form>
  );
}

function FieldInput({
  id,
  field,
  isMissing,
}: {
  id: string;
  field: FormField;
  /** 必須なのに空のまま入力完了を押されたか。赤枠にするだけで、文は出さない */
  isMissing: boolean;
}) {
  const defaultValue = field.default ?? "";
  const errorId = `${id}-error`;
  const isInvalid = isMissing || Boolean(field.error);
  const errorProps = {
    ...(isInvalid && { "aria-invalid": true }),
    ...(field.error && { "aria-describedby": errorId }),
  };
  const borderClassName = isInvalid ? "border-red-600" : "border-gray-300";
  // 日付は横に伸ばすとカレンダーのボタンが右端に離れるので、中身に合わせた幅にする
  const widthClassName = field.type === "date" ? "self-start" : "";
  const inputClassName = `rounded border px-2 py-1 ${borderClassName} ${widthClassName}`;
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-sm">
        {field.label}
      </label>
      {field.type === "select" ? (
        <select
          id={id}
          name={field.name}
          required={field.required}
          defaultValue={defaultValue}
          className={inputClassName}
          {...errorProps}
        >
          <option value="">選んでください</option>
          {field.options?.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
      ) : (
        <input
          id={id}
          name={field.name}
          type={field.type}
          required={field.required}
          defaultValue={defaultValue}
          className={inputClassName}
          {...errorProps}
        />
      )}
      {field.error && (
        <p id={errorId} className="text-sm text-red-600">
          {field.error}
        </p>
      )}
    </div>
  );
}

/** フォームの入力値を、エージェントに返す値にする。空の項目は含めず、number は数値にする */
function collectValues(fields: FormField[], formData: FormData): FormValues {
  const values: FormValues = {};
  for (const field of fields) {
    const raw = String(formData.get(field.name) ?? "").trim();
    if (raw === "") {
      continue;
    }
    values[field.name] = field.type === "number" ? Number(raw) : raw;
  }
  return values;
}
