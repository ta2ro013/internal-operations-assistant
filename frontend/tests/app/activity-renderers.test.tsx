import { render, screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { expect, it } from "vitest";
import { activityRenderers } from "@/app/activity-renderers";

it("就労証明書の進捗のアクティビティを受け取ったとき、進捗カードとして描くこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const renderer = activityRenderers.find(
    (candidate) => candidate.activityType === "certificate_progress",
  );
  const Render = renderer?.render;
  if (Render === undefined) {
    throw new Error("certificate_progress の描き方が登録されていない");
  }
  const props = {
    activityType: "certificate_progress",
    content: {
      steps: [{ label: "様式を探す", status: "running", detail: null }],
      pdfUrl: null,
      error: null,
    },
  } as unknown as ComponentProps<typeof Render>;

  // ---------------------
  // Act
  // ---------------------
  render(<Render {...props} />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByText("様式を探す")).toBeDefined();
});
