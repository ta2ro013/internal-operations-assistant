"use client";

import type { ReactActivityMessageRenderer } from "@copilotkit/react-core/v2";
import { CertificateProgressCard } from "@/components/certificate-progress";
import {
  type CertificateProgress,
  certificateProgressSchema,
} from "@/lib/certificate-progress";

const certificateProgressRenderer: ReactActivityMessageRenderer<CertificateProgress> =
  {
    activityType: "certificate_progress",
    agentId: "assistant",
    content: certificateProgressSchema,
    render: ({ content }) => <CertificateProgressCard {...content} />,
  };

/** エージェントが流すアクティビティの描き方。描き直しのたびに作り直さないよう、モジュールの中で1度だけ作る */
export const activityRenderers = [certificateProgressRenderer];
