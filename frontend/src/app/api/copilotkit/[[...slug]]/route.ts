import { HttpAgent } from "@ag-ui/client";
import {
  CopilotRuntime,
  createCopilotRuntimeHandler,
} from "@copilotkit/runtime/v2";

// エージェントの URL はサーバー側で実行時に読む。Docker では http://agent:8000/
const runtime = new CopilotRuntime({
  agents: {
    assistant: new HttpAgent({
      url: process.env.AGENT_URL ?? "http://localhost:8000/",
    }),
  },
});

const handler = createCopilotRuntimeHandler({
  runtime,
  basePath: "/api/copilotkit",
});

export const GET = handler;
export const POST = handler;
export const PATCH = handler;
export const DELETE = handler;
