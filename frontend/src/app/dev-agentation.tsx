"use client";

import { Agentation } from "agentation";

// agentation-mcp の既定のポート
const agentationEndpoint = "http://localhost:4747";

export function DevAgentation() {
  if (process.env.NODE_ENV !== "development") {
    return null;
  }
  return <Agentation endpoint={agentationEndpoint} />;
}
