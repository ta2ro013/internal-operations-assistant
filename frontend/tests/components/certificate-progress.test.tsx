import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { CertificateProgressCard } from "@/components/certificate-progress";
import type { CertificateProgress } from "@/lib/certificate-progress";

const labels = ["様式を探す", "様式をダウンロードする", "様式の内容を確認する"];

function progressWith(
  statuses: CertificateProgress["steps"][number]["status"][],
  overrides: Partial<CertificateProgress> = {},
): CertificateProgress {
  return {
    steps: statuses.map((status, index) => ({
      label: labels[index],
      status,
      detail: null,
    })),
    pdfUrl: null,
    error: null,
    warning: null,
    ...overrides,
  };
}

it("手順の状態を渡したとき、手順ごとに済み・実行中・待ちの印が付くこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const progress = progressWith(["done", "running", "pending"]);

  // ---------------------
  // Act
  // ---------------------
  render(<CertificateProgressCard {...progress} />);

  // ---------------------
  // Assert
  // ---------------------
  const items = screen.getAllByRole("listitem");
  expect(items.map((item) => item.getAttribute("data-status"))).toEqual([
    "done",
    "running",
    "pending",
  ]);
  expect(items[1].textContent).toContain("様式をダウンロードする");
});

it("手順に今の様子があるとき、その文が出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const progress = progressWith(["running", "pending", "pending"]);
  progress.steps[0].detail = "横浜市の就労証明書の様式を探しています";

  // ---------------------
  // Act
  // ---------------------
  render(<CertificateProgressCard {...progress} />);

  // ---------------------
  // Assert
  // ---------------------
  expect(
    screen.getByText("横浜市の就労証明書の様式を探しています"),
  ).toBeDefined();
});

it("PDF の URL があるとき、ダウンロードのリンクが出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const progress = progressWith(["done", "done", "done"], {
    pdfUrl: "/api/certificates/receipt-1",
  });

  // ---------------------
  // Act
  // ---------------------
  render(<CertificateProgressCard {...progress} />);

  // ---------------------
  // Assert
  // ---------------------
  const link = screen.getByRole("link", {
    name: "就労証明書（PDF）をダウンロード",
  });
  expect(link.getAttribute("href")).toBe("/api/certificates/receipt-1");
});

it("失敗の理由があるとき、理由が出て、ダウンロードのリンクは出ないこと", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const progress = progressWith(["failed", "pending", "pending"], {
    error: "川崎市の自治体独自の様式は見つかりませんでした",
  });

  // ---------------------
  // Act
  // ---------------------
  render(<CertificateProgressCard {...progress} />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByRole("alert").textContent).toContain(
    "川崎市の自治体独自の様式は見つかりませんでした",
  );
  expect(screen.queryByRole("link")).toBeNull();
});

it("注意があるとき、PDF のリンクと一緒に注意の文が出ること", () => {
  // ---------------------
  // Arrange
  // ---------------------
  const progress = progressWith(["done", "done", "done"], {
    pdfUrl: "/api/certificates/receipt-1",
    warning:
      "レイアウトに気になる点があります: PDF が 2 ページに分かれています",
  });

  // ---------------------
  // Act
  // ---------------------
  render(<CertificateProgressCard {...progress} />);

  // ---------------------
  // Assert
  // ---------------------
  expect(screen.getByRole("status").textContent).toContain(
    "PDF が 2 ページに分かれています",
  );
  expect(
    screen.getByRole("link", { name: "就労証明書（PDF）をダウンロード" }),
  ).toBeDefined();
});
