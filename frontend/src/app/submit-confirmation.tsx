"use client";

import {
  type InterruptRenderProps,
  useInterrupt,
} from "@copilotkit/react-core/v2";
import { useState } from "react";
import { ApplicationConfirmation } from "@/components/application-confirmation";
import { confirmationItems, hasFormDefinition } from "@/lib/form-labels";
import {
  isSubmitApprovalRequest,
  parseSubmitApproval,
} from "@/lib/submit-approval";

function SubmitApprovalRequest({ interrupt, resolve }: InterruptRenderProps) {
  const approval = parseSubmitApproval(interrupt);
  // 表示したフォームにない申請の種類は、エージェントが作った ID なので承認させない
  if (approval === undefined || !hasFormDefinition(approval.applicationId)) {
    return <UnreadableApproval onRevise={() => resolve({ approved: false })} />;
  }
  return (
    <ApplicationConfirmation
      items={confirmationItems(approval.applicationId, approval.values)}
      onApprove={() => resolve({ approved: true })}
      onRevise={() => resolve({ approved: false })}
    />
  );
}

/** 引数の形が崩れているか、知らない申請の種類で確認画面を出せないとき。承認はさせず、却下してフォームに戻す */
function UnreadableApproval({ onRevise }: { onRevise: () => void }) {
  const [isAnswered, setIsAnswered] = useState(false);
  return (
    <section className="my-2 rounded-lg border border-gray-300 p-4">
      <p role="alert" className="mb-3 text-sm text-red-600">
        申請内容を読み取れませんでした。
      </p>
      <button
        type="button"
        disabled={isAnswered}
        onClick={() => {
          setIsAnswered(true);
          onRevise();
        }}
        className="rounded border border-gray-300 px-4 py-2 disabled:text-gray-400"
      >
        修正する
      </button>
    </section>
  );
}

/** 申請送信ツールの承認要求を受けて、チャットに確認画面を出す。承認要求を扱う部品は画面に1つだけ置く */
export function SubmitConfirmation() {
  useInterrupt({
    agentId: "assistant",
    // 形の崩れた承認要求も受け取る。受け取らないと、何も出ないまま承認待ちで止まる
    enabled: (event) => isSubmitApprovalRequest(event.value),
    render: (props) => <SubmitApprovalRequest {...props} />,
  });
  return null;
}
