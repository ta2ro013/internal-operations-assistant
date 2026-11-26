export const e2ePort = 3100;
export const composeProject = "copilotkit-e2e";
// 進捗を見せるための待ち時間は、E2E では要らないので 0 にする。
// 手元の .env で本物の検索（brave）や本物の LLM にしていても、E2E は外のネットワークに出ないよう
// ダミーの検索と aimock で動かす
export const composeEnv = {
  ...process.env,
  FRONTEND_PORT: String(e2ePort),
  FILING_STEP_DELAY_SECONDS: "0",
  FORM_SEARCH: "dummy",
  LLM_PROVIDER: "aimock",
};
