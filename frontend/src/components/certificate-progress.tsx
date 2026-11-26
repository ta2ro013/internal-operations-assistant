import type { CertificateProgress } from "@/lib/certificate-progress";

type StepStatus = CertificateProgress["steps"][number]["status"];

const statusMarks: Record<StepStatus, string> = {
  done: "✓",
  running: "●",
  pending: "○",
  failed: "×",
};

const statusColors: Record<StepStatus, string> = {
  done: "text-green-700",
  running: "text-blue-600",
  pending: "text-gray-400",
  failed: "text-red-600",
};

export function CertificateProgressCard({
  steps,
  pdfUrl,
  error,
  warning,
}: CertificateProgress) {
  return (
    <section
      data-testid="certificate-progress"
      className="my-2 rounded-lg border border-gray-300 p-4"
    >
      <h2 className="mb-3 font-bold">就労証明書の作成</h2>
      <ol className="flex flex-col gap-2 text-sm">
        {steps.map((step) => (
          <li
            key={step.label}
            data-status={step.status}
            className={statusColors[step.status]}
          >
            <span aria-hidden="true" className="mr-2">
              {statusMarks[step.status]}
            </span>
            {step.label}
            {step.detail !== null && (
              <span className="ml-2 text-gray-500">{step.detail}</span>
            )}
          </li>
        ))}
      </ol>
      {error !== null && (
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      {warning !== null && (
        <output className="mt-3 block rounded bg-yellow-50 px-3 py-2 text-sm text-yellow-800">
          {warning}
        </output>
      )}
      {pdfUrl !== null && error === null && (
        <a
          href={pdfUrl}
          className="mt-3 inline-block rounded bg-blue-600 px-4 py-2 text-white"
        >
          就労証明書（PDF）をダウンロード
        </a>
      )}
    </section>
  );
}
