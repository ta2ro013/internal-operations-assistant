import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// 前のテストが描画した画面を残さない
afterEach(() => {
  cleanup();
});
