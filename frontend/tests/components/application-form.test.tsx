import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ApplicationForm } from "@/components/application-form";
import type { FormDefinition } from "@/lib/form-definition";

const definition: FormDefinition = {
  application_id: "certificate",
  title: "就労証明書の交付申請",
  fields: [
    {
      name: "name",
      label: "氏名",
      type: "text",
      required: true,
      options: null,
      default: "山田 花子",
    },
    {
      name: "purpose",
      label: "用途",
      type: "select",
      required: true,
      options: ["保育所の入所申込", "その他"],
      default: null,
    },
    {
      name: "purpose_detail",
      label: "用途（その他の場合）",
      type: "text",
      required: false,
      options: null,
      default: null,
    },
    {
      name: "copies",
      label: "部数",
      type: "number",
      required: false,
      options: null,
      default: 1,
    },
    {
      name: "needed_by",
      label: "必要な日",
      type: "date",
      required: true,
      options: null,
      default: null,
    },
  ],
};

function renderForm(
  props: Partial<Parameters<typeof ApplicationForm>[0]> = {},
) {
  const onSubmit = vi.fn();
  render(
    <ApplicationForm
      definition={definition}
      disabled={false}
      onSubmit={onSubmit}
      {...props}
    />,
  );
  return { onSubmit };
}

function submitButton() {
  return screen.getByRole("button", { name: "入力完了" });
}

it("項目定義を渡したとき、見出しと各項目の表示名が出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const labels = definition.fields.map((field) => field.label);

  // ---------------------
  // Act
  // ---------------------
  renderForm();

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByRole("heading", { name: definition.title })).toBeDefined();
  for (const label of labels) {
    expect(screen.getByLabelText(label)).toBeDefined();
  }
});

it("初期値がある項目のとき、その値が入力済みで出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const expectedName = "山田 花子";

  // ---------------------
  // Act
  // ---------------------
  renderForm();

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByLabelText<HTMLInputElement>("氏名").value).toBe(
    expectedName,
  );
  expect(screen.getByLabelText<HTMLInputElement>("部数").value).toBe("1");
});

it("select の項目のとき、選択肢が「選んでください」に続けて出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const expectedOptions = ["選んでください", "保育所の入所申込", "その他"];

  // ---------------------
  // Act
  // ---------------------
  renderForm();

  // ---------------------
  // Assert
  // ---------------------
  const select = screen.getByLabelText<HTMLSelectElement>("用途");
  expect([...select.options].map((option) => option.text)).toEqual(
    expectedOptions,
  );
});

it("必須項目が空のまま送ったとき、「必須項目を入力してください」が出て、送信されないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { onSubmit } = renderForm();

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(submitButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("必須項目を入力してください")).toBeDefined();
  expect(onSubmit).not.toHaveBeenCalled();
});

/** 入力欄が誤りあり（赤枠）になっているか */
function isInvalid(label: string): boolean {
  const input = screen.getByLabelText(label, { exact: true });
  return input.getAttribute("aria-invalid") === "true";
}

it("必須項目が空のまま送ったとき、空の必須項目だけが誤りありになり、項目の下に文は出ないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  renderForm();

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(submitButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(isInvalid("用途")).toBe(true);
  expect(isInvalid("必要な日")).toBe(true);
  expect(isInvalid("氏名")).toBe(false);
  expect(isInvalid("用途（その他の場合）")).toBe(false);
  expect(screen.queryByText("入力してください")).toBeNull();
});

it("空で誤りありになった必須項目に入力したとき、その項目の誤りが消えること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  renderForm();
  fireEvent.click(submitButton());

  // ---------------------
  // Act
  // ---------------------
  fireEvent.change(screen.getByLabelText("用途", { exact: true }), {
    target: { value: "その他" },
  });

  // ---------------------
  // Assert
  // ---------------------
  expect(isInvalid("用途")).toBe(false);
  expect(isInvalid("必要な日")).toBe(true);
});

it("すべて入力して送ったとき、number は数値にし、空の任意項目を除いた値で送信されること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const { onSubmit } = renderForm();
  fireEvent.change(screen.getByLabelText("用途"), {
    target: { value: "保育所の入所申込" },
  });
  fireEvent.change(screen.getByLabelText("必要な日"), {
    target: { value: "2026-12-20" },
  });

  // ---------------------
  // Act
  // ---------------------
  fireEvent.click(submitButton());

  // ---------------------
  // Assert
  // ---------------------
  expect(onSubmit).toHaveBeenCalledWith({
    name: "山田 花子",
    purpose: "保育所の入所申込",
    copies: 1,
    needed_by: "2026-12-20",
  });
});

it("disabled のとき、送信ボタンが押せないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const disabled = true;

  // ---------------------
  // Act
  // ---------------------
  renderForm({ disabled });

  // ---------------------
  // Assert
  // ---------------------
  expect(submitButton()).toHaveProperty("disabled", true);
});

it.each([
  ["項目がまだ届いていない", { application_id: "certificate" }],
  [
    "届いている途中の項目に、表示名がまだない",
    { ...definition, fields: [{ name: "name" }] },
  ],
])("%sとき、「フォームを準備しています…」が出ること", (_, partial) => {
  // ---------------------
  // Arrange
  // ---------------------
  const partialDefinition = partial as Partial<FormDefinition>;

  // ---------------------
  // Act
  // ---------------------
  renderForm({ definition: partialDefinition });

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("フォームを準備しています…")).toBeDefined();
  expect(screen.queryByRole("button")).toBeNull();
});

it("項目の選択肢と初期値のキーが省かれているとき、それらがないものとしてフォームが出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const withoutNullKeys = {
    application_id: "certificate",
    title: "就労証明書の交付申請",
    fields: [
      {
        name: "municipality",
        label: "提出先の自治体",
        type: "text",
        required: true,
      },
    ],
  } as Partial<FormDefinition>;

  // ---------------------
  // Act
  // ---------------------
  renderForm({ definition: withoutNullKeys });

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByLabelText<HTMLInputElement>("提出先の自治体").value).toBe(
    "",
  );
});

it("誤りのある項目のとき、その項目に誤りの内容が出て、入力欄が誤りありになること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const withError: FormDefinition = {
    ...definition,
    fields: definition.fields.map((field) =>
      field.name === "copies"
        ? { ...field, error: "5 以下にしてください" }
        : field,
    ),
  };

  // ---------------------
  // Act
  // ---------------------
  renderForm({ definition: withError });

  // ---------------------
  // Assert
  // ---------------------
  const copies = screen.getByLabelText("部数");
  expect(copies.getAttribute("aria-invalid")).toBe("true");
  expect(copies.getAttribute("aria-describedby")).not.toBeNull();
  expect(
    document.getElementById(copies.getAttribute("aria-describedby") ?? "")
      ?.textContent,
  ).toBe("5 以下にしてください");
  expect(screen.getByLabelText("氏名").getAttribute("aria-invalid")).toBeNull();
});

it("誤りのある項目があるとき、直して送り直すよう促す案内が出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const withError: FormDefinition = {
    ...definition,
    fields: [{ ...definition.fields[0], error: "入力してください" }],
  };

  // ---------------------
  // Act
  // ---------------------
  renderForm({ definition: withError });

  // ---------------------
  // Assert
  // ---------------------
  expect(
    screen.getByText(
      "入力内容に誤りがありました。赤字の項目を直してください。",
    ),
  ).toBeDefined();
});
