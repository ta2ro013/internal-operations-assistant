import {
  type ChatCompletionRequest,
  type ChatMessage,
  LLMock,
} from "@copilotkit/aimock";
import { afterEach, describe, expect, it } from "vitest";
import {
  answerCertificate,
  answerSubmission,
  lastToolCallArguments,
  lastToolResult,
  registerScenario,
  replyToUser,
  requestApplicationForm,
  requestApplicationTypes,
  requestedApplicationId,
  showApplicationChoices,
  showApplicationForm,
  submitApplication,
} from "../src/scenario";

function requestWith(messages: ChatMessage[]): ChatCompletionRequest {
  return { model: "mock-model", messages };
}

describe("replyToUser", () => {
  it("ユーザー発言が「こんにちは」のとき、受け取ったことを伝える返事を返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith([{ role: "user", content: "こんにちは" }]);

    // ---------------------
    // Act
    // ---------------------
    const result = replyToUser(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({ content: "「こんにちは」を受け取りました。" });
  });

  it("ユーザー発言が複数あるとき、最後の発言に返事をすること", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith([
      { role: "user", content: "1つ目" },
      { role: "assistant", content: "「1つ目」を受け取りました。" },
      { role: "user", content: "2つ目" },
    ]);

    // ---------------------
    // Act
    // ---------------------
    const result = replyToUser(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({ content: "「2つ目」を受け取りました。" });
  });

  it("改行と日本語を含む発言のとき、そのまま返事に含めること", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith([{ role: "user", content: "住所変更\nしたい" }]);

    // ---------------------
    // Act
    // ---------------------
    const result = replyToUser(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      content: "「住所変更\nしたい」を受け取りました。",
    });
  });

  it("ユーザー発言がないとき、見つからなかったことを伝える返事を返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith([{ role: "system", content: "指示文" }]);

    // ---------------------
    // Act
    // ---------------------
    const result = replyToUser(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({ content: "メッセージが見つかりませんでした。" });
  });
});

const definitionWith = (municipality: string | null) => ({
  application_id: "certificate",
  title: "就労証明書の交付申請",
  fields: [
    {
      name: "name",
      label: "氏名",
      type: "text",
      required: true,
      default: "山田 花子",
    },
    {
      name: "municipality",
      label: "提出先の自治体",
      type: "text",
      required: true,
      default: municipality,
    },
  ],
});
const formDefinition = JSON.stringify(definitionWith(null));
const submitArguments = JSON.stringify({
  application_id: "certificate",
  values: { municipality: "横浜市" },
});

function toolCallTurn(id: string, name: string, args: string): ChatMessage {
  return {
    role: "assistant",
    content: null,
    tool_calls: [{ id, type: "function", function: { name, arguments: args } }],
  };
}

function toolResult(id: string, content: string): ChatMessage {
  return { role: "tool", content, tool_call_id: id };
}

const askCertificate: ChatMessage = {
  role: "user",
  content: "就労証明書がほしい",
};
const askApplicationTypes: ChatMessage = {
  role: "user",
  content: "他にどんな申請がありますか？",
};
const certificateType = {
  id: "certificate",
  name: "就労証明書の交付申請",
  description: "保育所の入所手続きなどに使う就労証明書の発行を依頼する",
  path: "/application/certificate",
};
const addressType = {
  id: "address",
  name: "住所変更届",
  description: "引っ越して住所が変わったことを届け出る",
  path: "/application/address",
};
const afterListApplicationTypes = (
  ask: string,
  types: object[] = [certificateType, addressType],
): ChatMessage[] => [
  { role: "user", content: ask },
  toolCallTurn("call-0", "list_application_types", "{}"),
  toolResult("call-0", JSON.stringify(types)),
];
const afterGetApplicationForm: ChatMessage[] = [
  askCertificate,
  toolCallTurn(
    "call-1",
    "get_application_form",
    '{"application_id":"certificate"}',
  ),
  toolResult("call-1", formDefinition),
];
const afterShowApplicationForm: ChatMessage[] = [
  ...afterGetApplicationForm,
  toolCallTurn("call-2", "show_application_form", formDefinition),
  toolResult("call-2", '{"municipality":"横浜市"}'),
];
const afterSubmitWith = (result: string): ChatMessage[] => [
  ...afterShowApplicationForm,
  toolCallTurn("call-3", "submit_application", submitArguments),
  toolResult("call-3", result),
];
const afterApproved = afterSubmitWith('{"id":"receipt-1","status":"received"}');
const afterAddressApproved: ChatMessage[] = [
  toolCallTurn(
    "call-3",
    "submit_application",
    JSON.stringify({ application_id: "address", values: {} }),
  ),
  toolResult("call-3", '{"id":"receipt-2","status":"received"}'),
];
const afterCertificateWith = (result: string): ChatMessage[] => [
  ...afterApproved,
  toolCallTurn("call-4", "create_certificate", '{"receipt_id":"receipt-1"}'),
  toolResult("call-4", result),
];
const afterRejected = afterSubmitWith(
  "Error: Tool call invocation was rejected by user.",
);
const invalidForm = {
  application_id: "certificate",
  title: "就労証明書の交付申請",
  fields: [
    {
      name: "municipality",
      label: "提出先の自治体",
      type: "text",
      required: true,
      options: null,
      default: null,
      error: "入力してください",
    },
  ],
};
const afterInvalid = afterSubmitWith(
  JSON.stringify({ status: "invalid", form: invalidForm }),
);

describe("lastToolResult", () => {
  it("最後のメッセージがツールの結果のとき、呼んだツールの名前と結果の中身を返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterGetApplicationForm);

    // ---------------------
    // Act
    // ---------------------
    const result = lastToolResult(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      name: "get_application_form",
      content: formDefinition,
    });
  });

  it("最後のメッセージがユーザー発言のとき、undefined を返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith([...afterShowApplicationForm, askCertificate]);

    // ---------------------
    // Act
    // ---------------------
    const result = lastToolResult(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toBeUndefined();
  });
});

describe("lastToolCallArguments", () => {
  it("その名前のツール呼び出しがあるとき、最後の呼び出しの引数を返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterApproved);

    // ---------------------
    // Act
    // ---------------------
    const result = lastToolCallArguments(req, "show_application_form");

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toBe(formDefinition);
  });

  it("その名前のツール呼び出しがないとき、undefined を返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterGetApplicationForm);

    // ---------------------
    // Act
    // ---------------------
    const result = lastToolCallArguments(req, "submit_application");

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toBeUndefined();
  });
});

describe("requestedApplicationId", () => {
  it.each([
    ["就労証明書がほしい", "certificate"],
    ["引っ越しました", "address"],
    ["住所を変えたい", "address"],
    ["就労証明書の住所欄を直したい", "certificate"],
    ["こんにちは", undefined],
  ])("依頼が「%s」のとき、%s を返すこと", (text, expected) => {
    // ---------------------
    // Arrange・Act
    // ---------------------
    const result = requestedApplicationId(text);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toBe(expected);
  });
});

describe("申請フォームの流れ", () => {
  it.each([
    ["就労証明書がほしい", "certificate"],
    ["引っ越したので住所を変えたい", "address"],
  ])("一覧の結果のあと、依頼が「%s」なら get_application_form を %s で呼ぶこと", (ask, expectedId) => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterListApplicationTypes(ask));

    // ---------------------
    // Act
    // ---------------------
    const result = requestApplicationForm(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      toolCalls: [
        {
          name: "get_application_form",
          arguments: JSON.stringify({ application_id: expectedId }),
        },
      ],
    });
  });

  it("一覧に選んだ申請がないとき、該当する申請が見つからなかったと返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(
      afterListApplicationTypes("引っ越しました", [certificateType]),
    );

    // ---------------------
    // Act
    // ---------------------
    const result = requestApplicationForm(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({ content: "該当する申請が見つかりませんでした。" });
  });

  it("申請の依頼のとき、list_application_types を呼ぶこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith([{ role: "user", content: "引っ越しました" }]);

    // ---------------------
    // Act
    // ---------------------
    const result = requestApplicationTypes(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      toolCalls: [{ name: "list_application_types", arguments: "{}" }],
    });
  });

  it("get_application_form の結果のあと、同じ中身を引数にして show_application_form を呼ぶこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterGetApplicationForm);

    // ---------------------
    // Act
    // ---------------------
    const result = showApplicationForm(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      toolCalls: [{ name: "show_application_form", arguments: formDefinition }],
    });
  });

  it("show_application_form の結果のあと、申請の種類の ID と入力値を渡して submit_application を呼ぶこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterShowApplicationForm);

    // ---------------------
    // Act
    // ---------------------
    const result = submitApplication(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      toolCalls: [{ name: "submit_application", arguments: submitArguments }],
    });
  });

  it("住所変更届が受け付けられたとき、受付番号を伝えること", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterAddressApproved);

    // ---------------------
    // Act
    // ---------------------
    const result = answerSubmission(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      content: "申請を受け付けました。受付番号: receipt-2",
    });
  });

  it("就労証明書が受け付けられたとき、受付番号を渡して create_certificate を呼ぶこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterApproved);

    // ---------------------
    // Act
    // ---------------------
    const result = answerSubmission(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      toolCalls: [
        {
          name: "create_certificate",
          arguments: JSON.stringify({ receipt_id: "receipt-1" }),
        },
      ],
    });
  });

  it.each([
    [
      "作成できた",
      '{"status":"created","pdfUrl":"/api/certificates/receipt-1"}',
      "就労証明書を作成しました。上のリンクからダウンロードできます。",
    ],
    [
      "注意つきで作成できた",
      '{"status":"created","pdfUrl":"/api/certificates/receipt-1","warning":"レイアウトに気になる点があります: PDF が 2 ページに分かれています"}',
      "就労証明書を作成しました。上のリンクからダウンロードできます。ただし、レイアウトに気になる点があるので、内容を確かめてください。",
    ],
    [
      "作成できなかった",
      "Error: Function failed.",
      "就労証明書を作成できませんでした。",
    ],
  ])("就労証明書を%sとき、そのことを伝えること", (_, result, expected) => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterCertificateWith(result));

    // ---------------------
    // Act
    // ---------------------
    const answer = answerCertificate(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(answer).toEqual({ content: expected });
  });

  it("社員が申請を却下したとき、入力値を初期値にしてフォームを出し直すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterRejected);

    // ---------------------
    // Act
    // ---------------------
    const result = answerSubmission(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      toolCalls: [
        {
          name: "show_application_form",
          arguments: JSON.stringify(definitionWith("横浜市")),
        },
      ],
    });
  });

  it("申請 API が入力値の誤りを返したとき、結果の form をそのまま渡してフォームを出し直させること", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterInvalid);

    // ---------------------
    // Act
    // ---------------------
    const result = answerSubmission(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      content:
        "入力内容に誤りがありました。赤字の項目を直して、もう一度入力完了を押してください。",
      toolCalls: [
        {
          name: "show_application_form",
          arguments: JSON.stringify(invalidForm),
        },
      ],
    });
  });

  it("入力値の誤りの結果に form がないとき、誤りがあったと伝えること", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(afterSubmitWith('{"status":"invalid"}'));

    // ---------------------
    // Act
    // ---------------------
    const result = answerSubmission(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({ content: "申請の内容に誤りがありました。" });
  });
});

type CompletionMessage = {
  content: string | null;
  tool_calls?: { function: { name: string; arguments: string } }[];
};

async function complete(
  url: string,
  messages: ChatMessage[],
): Promise<CompletionMessage> {
  const response = await fetch(`${url}/v1/chat/completions`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ model: "mock-model", stream: false, messages }),
  });
  const body = (await response.json()) as {
    choices: { message: CompletionMessage }[];
  };
  return body.choices[0].message;
}

describe("申請の種類を聞かれたときの流れ", () => {
  it("一覧の結果のあと、申請の名前のボタンを show_choices で出すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith(
      afterListApplicationTypes("他にどんな申請がありますか？"),
    );

    // ---------------------
    // Act
    // ---------------------
    const result = showApplicationChoices(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({
      content: "現在利用できる申請は次のとおりです。",
      toolCalls: [
        {
          name: "show_choices",
          arguments: JSON.stringify({
            choices: [
              {
                label: "就労証明書の交付申請を申請する",
                message: "就労証明書の交付申請を申請したい",
                description: certificateType.description,
              },
              {
                label: "住所変更届を申請する",
                message: "住所変更届を申請したい",
                description: addressType.description,
              },
            ],
          }),
        },
      ],
    });
  });

  it("一覧の結果が読めないとき、申請が見つからなかったと返すこと", () => {
    // ---------------------
    // Arrange
    // ---------------------
    const req = requestWith([
      { role: "user", content: "どんな申請がありますか？" },
      toolCallTurn("call-0", "list_application_types", "{}"),
      toolResult("call-0", "Error: Function failed."),
    ]);

    // ---------------------
    // Act
    // ---------------------
    const result = showApplicationChoices(req);

    // ---------------------
    // Assert
    // ---------------------
    expect(result).toEqual({ content: "申請の種類が見つかりませんでした。" });
  });
});

describe("registerScenario", () => {
  let mock: LLMock | undefined;

  async function startMock(): Promise<string> {
    mock = new LLMock({ port: 0 });
    registerScenario(mock);
    return mock.start();
  }

  afterEach(async () => {
    await mock?.stop();
  });

  it("Chat Completions にユーザー発言を送ったとき、台本どおりの返事が返ること", async () => {
    // ---------------------
    // Arrange
    // ---------------------
    const url = await startMock();

    // ---------------------
    // Act
    // ---------------------
    const message = await complete(url, [
      { role: "user", content: "こんにちは" },
    ]);

    // ---------------------
    // Assert
    // ---------------------
    expect(message.content).toBe("「こんにちは」を受け取りました。");
  });

  it.each([
    [
      "「就労証明書がほしい」と送った",
      "list_application_types",
      [askCertificate],
    ],
    [
      "申請の種類の一覧の結果を送った",
      "get_application_form",
      afterListApplicationTypes("就労証明書がほしい"),
    ],
    [
      "get_application_form の結果を送った",
      "show_application_form",
      afterGetApplicationForm,
    ],
    [
      "show_application_form の結果を送った",
      "submit_application",
      afterShowApplicationForm,
    ],
    ["申請を却下した結果を送った", "show_application_form", afterRejected],
    [
      "「他にどんな申請がありますか？」と送った",
      "list_application_types",
      [askApplicationTypes],
    ],
    [
      "申請の種類を聞いたあとに一覧の結果を送った",
      "show_choices",
      afterListApplicationTypes("他にどんな申請がありますか？"),
    ],
  ])("%sとき、%s を呼ぶ返事が返ること", async (_, expectedTool, messages) => {
    // ---------------------
    // Arrange
    // ---------------------
    const url = await startMock();

    // ---------------------
    // Act
    // ---------------------
    const message = await complete(url, messages);

    // ---------------------
    // Assert
    // ---------------------
    expect(message.tool_calls?.[0].function.name).toBe(expectedTool);
  });

  it("就労証明書を作成した結果を送ったとき、作成したと伝える返事が返ること", async () => {
    // ---------------------
    // Arrange
    // ---------------------
    const url = await startMock();

    // ---------------------
    // Act
    // ---------------------
    const message = await complete(
      url,
      afterCertificateWith(
        '{"status":"created","pdfUrl":"/api/certificates/receipt-1"}',
      ),
    );

    // ---------------------
    // Assert
    // ---------------------
    expect(message.content).toBe(
      "就労証明書を作成しました。上のリンクからダウンロードできます。",
    );
  });
});
