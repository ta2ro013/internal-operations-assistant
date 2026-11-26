import { CopilotChat } from "@copilotkit/react-core/v2";
import { ApplicationFormTool } from "./application-form-tool";
import { chatLabels } from "./chat-labels";
import { ChoicesTool } from "./choices-tool";
import { SubmitConfirmation } from "./submit-confirmation";

export default function Home() {
  return (
    // チャットのウェルカム画面は親の高さの中で縦中央に置かれるので、画面の高さいっぱいに広げる
    <main className="flex h-dvh flex-col">
      <header className="flex shrink-0 items-center gap-2.5 px-5 py-4">
        <span
          aria-hidden="true"
          className="grid size-7 place-items-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-500 text-white shadow-sm shadow-indigo-500/30"
        >
          <SparkleIcon />
        </span>
        <h1 className="font-semibold text-gray-900 text-sm tracking-tight">
          事務アシスタント
        </h1>
      </header>
      <ApplicationFormTool />
      <ChoicesTool />
      <SubmitConfirmation />
      <CopilotChat
        agentId="assistant"
        labels={chatLabels}
        className="min-h-0 flex-1"
      />
    </main>
  );
}

function SparkleIcon() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="currentColor"
      className="size-4"
    >
      <path d="M12 2.5c.4 0 .7.3.8.7l1.1 4.4a3 3 0 0 0 2.2 2.2l4.4 1.1a.8.8 0 0 1 0 1.6l-4.4 1.1a3 3 0 0 0-2.2 2.2l-1.1 4.4a.8.8 0 0 1-1.6 0l-1.1-4.4a3 3 0 0 0-2.2-2.2l-4.4-1.1a.8.8 0 0 1 0-1.6l4.4-1.1a3 3 0 0 0 2.2-2.2l1.1-4.4c.1-.4.4-.7.8-.7Z" />
    </svg>
  );
}
