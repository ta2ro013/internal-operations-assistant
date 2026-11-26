import { expect, it } from "vitest";
import {
  type FormDefinition,
  withSubmittedValues,
} from "@/lib/form-definition";

const definition: FormDefinition = {
  application_id: "certificate",
  title: "就労証明書の交付申請",
  fields: [
    {
      name: "copies",
      label: "部数",
      type: "number",
      required: false,
      default: 6,
      error: "5 以下にしてください",
    },
    {
      name: "municipality",
      label: "提出先の自治体",
      type: "text",
      required: true,
      default: "横浜市",
    },
  ],
};

it("送った入力値を読めるとき、各項目の初期値が送った値になり、送っていない項目は元の初期値のままになること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const result = JSON.stringify({ copies: 2 });

  // ---------------------
  // Act
  // ---------------------
  const shown = withSubmittedValues(definition, result);

  // ---------------------
  // Assert
  // ---------------------
  expect(shown.fields.map((field) => field.default)).toEqual([2, "横浜市"]);
});

it("誤りの付いた項目定義に送った入力値を入れたとき、誤りの内容が消えること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const result = JSON.stringify({ copies: 2, municipality: "横浜市" });

  // ---------------------
  // Act
  // ---------------------
  const shown = withSubmittedValues(definition, result);

  // ---------------------
  // Assert
  // ---------------------
  expect(shown.fields.map((field) => field.error)).toEqual([
    undefined,
    undefined,
  ]);
});

it("送った入力値を読めないとき、項目定義をそのまま返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const result = "not json";

  // ---------------------
  // Act
  // ---------------------
  const shown = withSubmittedValues(definition, result);

  // ---------------------
  // Assert
  // ---------------------
  expect(shown).toBe(definition);
});
