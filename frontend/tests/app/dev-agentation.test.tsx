import { render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { DevAgentation } from "@/app/dev-agentation";

// Agentation はブラウザーの DOM を広く触るので、受け取った endpoint だけを見せる偽物に差し替える
vi.mock("agentation", () => ({
  Agentation: ({ endpoint }: { endpoint?: string }) => (
    <div data-testid="agentation" data-endpoint={endpoint} />
  ),
}));

afterEach(() => {
  vi.unstubAllEnvs();
});

it("開発サーバーで動いているとき、Agentation のツールバーが MCP サーバーにつながること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  vi.stubEnv("NODE_ENV", "development");
  const expectedEndpoint = "http://localhost:4747";

  // ---------------------
  // Act
  // ---------------------
  render(<DevAgentation />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByTestId("agentation").getAttribute("data-endpoint")).toBe(
    expectedEndpoint,
  );
});

it("本番ビルドで動いているとき、Agentation のツールバーが表示されないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  vi.stubEnv("NODE_ENV", "production");

  // ---------------------
  // Act
  // ---------------------
  render(<DevAgentation />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.queryByTestId("agentation")).toBeNull();
});
