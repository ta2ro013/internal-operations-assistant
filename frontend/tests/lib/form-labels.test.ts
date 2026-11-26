import { expect, it } from "vitest";
import {
  confirmationItems,
  hasFormDefinition,
  labelFor,
  rememberFormDefinition,
} from "@/lib/form-labels";

it("覚えた項目定義の項目のとき、その表示名を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  rememberFormDefinition({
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
  });

  // ---------------------
  // Act
  // ---------------------
  const label = labelFor("certificate", "municipality");

  // ---------------------
  // Assert
  // ---------------------
  expect(label).toBe("提出先の自治体");
});

it("知らない申請の種類や項目のとき、項目名をそのまま返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const name = "copies";

  // ---------------------
  // Act
  // ---------------------
  const label = labelFor("unknown", name);

  // ---------------------
  // Assert
  // ---------------------
  expect(label).toBe(name);
});

it("覚えた項目定義の申請のとき、入力値を項目定義の順に表示名付きで並べ、知らない項目を後ろに置くこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  rememberFormDefinition({
    application_id: "address",
    title: "住所変更届",
    fields: [
      { name: "name", label: "氏名", type: "text", required: true },
      {
        name: "new_address",
        label: "新しい住所",
        type: "text",
        required: true,
      },
      { name: "moved_on", label: "引っ越した日", type: "date", required: true },
    ],
  });
  const values = {
    extra: "x",
    moved_on: "2026-11-01",
    name: "山田 花子",
  };

  // ---------------------
  // Act
  // ---------------------
  const items = confirmationItems("address", values);

  // ---------------------
  // Assert
  // ---------------------
  expect(items).toEqual([
    { label: "氏名", value: "山田 花子" },
    { label: "引っ越した日", value: "2026-11-01" },
    { label: "extra", value: "x" },
  ]);
});

it.each([
  ["フォームを表示した申請の種類", true, "certificate"],
  ["フォームを表示していない申請の種類", false, "unknown"],
])("%sのとき、%s を返すこと", (_, expected, id) => {
  // ---------------------
  // Arrange
  // ---------------------
  rememberFormDefinition({
    application_id: "certificate",
    title: "就労証明書の交付申請",
    fields: [],
  });

  // ---------------------
  // Act
  // ---------------------
  const isKnown = hasFormDefinition(id);

  // ---------------------
  // Assert
  // ---------------------
  expect(isKnown).toBe(expected);
});
