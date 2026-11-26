import { expect, it } from "vitest";
import { parseSubmitApproval } from "@/lib/submit-approval";

function approvalRequest(name: string, args: unknown) {
  return {
    id: "af-call-1",
    reason: "tool_call",
    metadata: {
      agent_framework: {
        type: "function_approval_request",
        function_call: { call_id: "call-1", name, arguments: args },
      },
    },
  };
}

it("submit_application の承認要求のとき、申請の種類の ID と入力値を返すこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const interrupt = approvalRequest("submit_application", {
    application_id: "certificate",
    values: { municipality: "横浜市", copies: 2 },
  });

  // ---------------------
  // Act
  // ---------------------
  const approval = parseSubmitApproval(interrupt);

  // ---------------------
  // Assert
  // ---------------------
  expect(approval).toEqual({
    applicationId: "certificate",
    values: { municipality: "横浜市", copies: 2 },
  });
});

it.each([
  [
    "ほかのツールの承認要求",
    approvalRequest("delete_application", {
      application_id: "certificate",
      values: {},
    }),
  ],
  [
    "入力値がない承認要求",
    approvalRequest("submit_application", { application_id: "certificate" }),
  ],
  ["承認要求でない値", { id: "x", reason: "other" }],
])("%sのとき、undefined を返すこと", (_, interrupt) => {
  // ---------------------
  // Arrange・Act
  // ---------------------
  const approval = parseSubmitApproval(interrupt);

  // ---------------------
  // Assert
  // ---------------------
  expect(approval).toBeUndefined();
});
