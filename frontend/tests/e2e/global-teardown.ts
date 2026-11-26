import { execSync } from "node:child_process";
import { composeEnv, composeProject } from "./compose";

export default function globalTeardown() {
  execSync(`docker compose -p ${composeProject} down`, {
    cwd: "..",
    env: composeEnv,
    stdio: "inherit",
  });
}
