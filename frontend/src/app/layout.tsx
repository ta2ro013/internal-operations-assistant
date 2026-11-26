import type { Metadata } from "next";
import { Suspense } from "react";
import "@copilotkit/react-core/v2/styles.css";
import "./globals.css";
import { DevAgentation } from "./dev-agentation";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "事務アシスタント",
  description: "CopilotKit の Generative UI を試すサンプルアプリ",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="ja">
      <body>
        {/* CopilotKit は描画中に ID を作るので、事前描画せず、アクセスのたびに描画する */}
        <Suspense>
          <Providers>{children}</Providers>
        </Suspense>
        <DevAgentation />
      </body>
    </html>
  );
}
