"use client";

import { CopilotKit } from "@copilotkit/react-core/v2";
import type { ReactNode } from "react";
import { activityRenderers } from "./activity-renderers";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <CopilotKit
      runtimeUrl="/api/copilotkit"
      agent="assistant"
      useSingleEndpoint={false}
      renderActivityMessages={activityRenderers}
    >
      {children}
    </CopilotKit>
  );
}
