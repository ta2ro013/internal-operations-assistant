import {
  type ChatCompletionRequest,
  type FixtureResponse,
  getTextContent,
  type LLMock,
} from "@copilotkit/aimock";

/** 最後のユーザー発言を受け取ったことを伝える返事を作る */
export function replyToUser(req: ChatCompletionRequest): FixtureResponse {
  const lastUser = req.messages.findLast((message) => message.role === "user");
  if (lastUser === undefined) {
    return { content: "メッセージが見つかりませんでした。" };
  }
  const text = getTextContent(lastUser.content) ?? "";
  return { content: `「${text}」を受け取りました。` };
}

/** 最後のメッセージがツールの結果なら、呼んだツールの名前と結果の中身を返す */
export function lastToolResult(
  req: ChatCompletionRequest,
): { name: string; content: string } | undefined {
  const last = req.messages.at(-1);
  if (last?.role !== "tool") {
    return undefined;
  }
  const call = req.messages
    .flatMap((message) => message.tool_calls ?? [])
    .find((toolCall) => toolCall.id === last.tool_call_id);
  if (call === undefined) {
    return undefined;
  }
  return {
    name: call.function.name,
    content: getTextContent(last.content) ?? "",
  };
}

/**
 * 申請の種類ごとの手がかりの言葉。本物の LLM の代わりに、依頼の言葉から申請を選ぶ。
 * 上から順に調べるので、「就労証明書の住所欄」のような依頼は就労証明書になる
 */
export const APPLICATION_KEYWORDS: Record<string, string[]> = {
  certificate: ["就労証明書"],
  address: ["住所", "引っ越"],
};

/** 依頼の言葉に手がかりの言葉が含まれる申請の ID を返す */
export function requestedApplicationId(text: string): string | undefined {
  return Object.entries(APPLICATION_KEYWORDS).find(([, keywords]) =>
    keywords.some((keyword) => text.includes(keyword)),
  )?.[0];
}

/** 申請の種類を聞いているか。本物の LLM の代わりに、決まった言葉で見分ける */
export function isAskingApplicationTypes(text: string): boolean {
  return text.includes("どんな申請");
}

/** 申請の依頼を受けたら、まず申請の種類の一覧を読ませる */
export function requestApplicationTypes(
  _req: ChatCompletionRequest,
): FixtureResponse {
  return { toolCalls: [{ name: "list_application_types", arguments: "{}" }] };
}

/** 申請の種類の一覧から依頼に合う申請を選び、フォームの項目定義を作らせる */
export function requestApplicationForm(
  req: ChatCompletionRequest,
): FixtureResponse {
  const types = (parseJsonArray(lastToolResult(req)?.content ?? "") ?? []) as {
    id?: unknown;
  }[];
  const requestedId = requestedApplicationId(lastUserText(req));
  const isListed = types.some((type) => type.id === requestedId);
  if (requestedId === undefined || !isListed) {
    return { content: "該当する申請が見つかりませんでした。" };
  }
  return {
    toolCalls: [
      {
        name: "get_application_form",
        arguments: JSON.stringify({ application_id: requestedId }),
      },
    ],
  };
}

/** 申請の種類の一覧から、申請ごとに「申請する」ボタンを出させる */
export function showApplicationChoices(
  req: ChatCompletionRequest,
): FixtureResponse {
  const types = (parseJsonArray(lastToolResult(req)?.content ?? "") ?? []) as {
    name?: unknown;
    description?: unknown;
  }[];
  const choices = types
    .filter((type) => typeof type.name === "string")
    .map((type) => ({
      label: `${type.name}を申請する`,
      message: `${type.name}を申請したい`,
      description: type.description,
    }));
  if (choices.length === 0) {
    return { content: "申請の種類が見つかりませんでした。" };
  }
  return {
    content: "現在利用できる申請は次のとおりです。",
    toolCalls: [
      { name: "show_choices", arguments: JSON.stringify({ choices }) },
    ],
  };
}

function lastUserText(req: ChatCompletionRequest): string {
  const lastUser = req.messages.findLast((message) => message.role === "user");
  return getTextContent(lastUser?.content ?? null) ?? "";
}

function parseJsonArray(text: string): unknown[] | undefined {
  try {
    const parsed: unknown = JSON.parse(text);
    return Array.isArray(parsed) ? parsed : undefined;
  } catch {
    return undefined;
  }
}

/** get_application_form が返した項目定義を、そのまま渡してフォームを出させる */
export function showApplicationForm(
  req: ChatCompletionRequest,
): FixtureResponse {
  return {
    toolCalls: [
      {
        name: "show_application_form",
        arguments: lastToolResult(req)?.content ?? "{}",
      },
    ],
  };
}

/** その名前のツールを最後に呼んだときの引数（JSON の文字列）を返す */
export function lastToolCallArguments(
  req: ChatCompletionRequest,
  name: string,
): string | undefined {
  return req.messages
    .flatMap((message) => message.tool_calls ?? [])
    .findLast((toolCall) => toolCall.function.name === name)?.function
    .arguments;
}

/** フォームの入力値を、申請の種類の ID と一緒に submit_application に渡す */
export function submitApplication(req: ChatCompletionRequest): FixtureResponse {
  const definition = JSON.parse(
    lastToolCallArguments(req, "show_application_form") ?? "{}",
  );
  const values = JSON.parse(lastToolResult(req)?.content ?? "{}");
  return {
    toolCalls: [
      {
        name: "submit_application",
        arguments: JSON.stringify({
          application_id: definition.application_id,
          values,
        }),
      },
    ],
  };
}

/**
 * submit_application の結果に答える。
 * 社員が却下したら、入力値を初期値にしてフォームを出し直す。入力値に誤りがあれば、結果の form でフォームを出し直す。
 * 受け付けられたら、就労証明書は証明書を作らせ、それ以外は受付番号を伝える
 */
export function answerSubmission(req: ChatCompletionRequest): FixtureResponse {
  const content = lastToolResult(req)?.content ?? "";
  if (content.includes("rejected by user")) {
    return reviseApplicationForm(req);
  }
  const result = parseJson(content);
  if (result?.status === "invalid" && isObject(result.form)) {
    // 送った値と誤りの内容が入った項目定義で、フォームを出し直させる
    return {
      content:
        "入力内容に誤りがありました。赤字の項目を直して、もう一度入力完了を押してください。",
      toolCalls: [
        {
          name: "show_application_form",
          arguments: JSON.stringify(result.form),
        },
      ],
    };
  }
  if (result?.status !== "received") {
    return { content: "申請の内容に誤りがありました。" };
  }
  const { application_id } = JSON.parse(
    lastToolCallArguments(req, "submit_application") ?? "{}",
  ) as { application_id?: string };
  if (application_id === "certificate") {
    // 就労証明書は、受け付けたあと申請エージェントに証明書を作らせる
    return {
      toolCalls: [
        {
          name: "create_certificate",
          arguments: JSON.stringify({ receipt_id: result.id }),
        },
      ],
    };
  }
  return { content: `申請を受け付けました。受付番号: ${result.id}` };
}

/** create_certificate の結果に答える */
export function answerCertificate(req: ChatCompletionRequest): FixtureResponse {
  const result = parseJson(lastToolResult(req)?.content ?? "");
  if (result?.status === "created") {
    const notice = result.warning
      ? "ただし、レイアウトに気になる点があるので、内容を確かめてください。"
      : "";
    return {
      content: `就労証明書を作成しました。上のリンクからダウンロードできます。${notice}`,
    };
  }
  return { content: "就労証明書を作成できませんでした。" };
}

function reviseApplicationForm(req: ChatCompletionRequest): FixtureResponse {
  const definition = JSON.parse(
    lastToolCallArguments(req, "show_application_form") ?? "{}",
  ) as { fields?: { name: string; default: unknown }[] };
  const { values } = JSON.parse(
    lastToolCallArguments(req, "submit_application") ?? "{}",
  ) as { values?: Record<string, unknown> };
  const fields = (definition.fields ?? []).map((field) => ({
    ...field,
    default: values?.[field.name] ?? field.default,
  }));
  return {
    toolCalls: [
      {
        name: "show_application_form",
        arguments: JSON.stringify({ ...definition, fields }),
      },
    ],
  };
}

function parseJson(text: string): Record<string, unknown> | undefined {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isLastToolResultOf(name: string) {
  return (req: ChatCompletionRequest) => lastToolResult(req)?.name === name;
}

function isListResultForTypesQuestion(req: ChatCompletionRequest) {
  return (
    isLastToolResultOf("list_application_types")(req) &&
    isAskingApplicationTypes(lastUserText(req))
  );
}

function isLastUserMessageAskingTypes(req: ChatCompletionRequest) {
  const last = req.messages.at(-1);
  return (
    last?.role === "user" &&
    isAskingApplicationTypes(getTextContent(last.content) ?? "")
  );
}

function isLastUserMessageAboutApplication(req: ChatCompletionRequest) {
  const last = req.messages.at(-1);
  return (
    last?.role === "user" &&
    requestedApplicationId(getTextContent(last.content) ?? "") !== undefined
  );
}

/**
 * 台本を aimock に登録する。
 * フィクスチャは登録順に試されるので、ツールの結果への反応を先に、すべてに当たるものを最後に置く。
 */
export function registerScenario(mock: LLMock): void {
  mock.on(
    { predicate: isLastToolResultOf("create_certificate") },
    answerCertificate,
  );
  mock.on(
    { predicate: isLastToolResultOf("submit_application") },
    answerSubmission,
  );
  mock.on(
    { predicate: isLastToolResultOf("show_application_form") },
    submitApplication,
  );
  mock.on(
    { predicate: isLastToolResultOf("get_application_form") },
    showApplicationForm,
  );
  mock.on({ predicate: isListResultForTypesQuestion }, showApplicationChoices);
  mock.on(
    { predicate: isLastToolResultOf("list_application_types") },
    requestApplicationForm,
  );
  mock.on({ predicate: isLastUserMessageAskingTypes }, requestApplicationTypes);
  mock.on(
    { predicate: isLastUserMessageAboutApplication },
    requestApplicationTypes,
  );
  mock.on({ predicate: () => true }, replyToUser);
}
