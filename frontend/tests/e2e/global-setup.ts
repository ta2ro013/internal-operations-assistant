import { execSync } from "node:child_process";
import { composeEnv, composeProject } from "./compose";

// Docker Compose でアプリ一式を起動し、ヘルスチェックが通るまで待つ。
// 起動できなければ例外でテスト全体を失敗させる（skip しない）
export default function globalSetup() {
  execSync(`docker compose -p ${composeProject} up --build --wait`, {
    cwd: "..",
    env: composeEnv,
    stdio: "inherit",
  });
}
