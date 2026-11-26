"use client";

import { useState } from "react";

type ApplicationConfirmationProps = {
  items: { label: string; value: string | number }[];
  onApprove: () => void;
  onRevise: () => void;
};

export function ApplicationConfirmation({
  items,
  onApprove,
  onRevise,
}: ApplicationConfirmationProps) {
  // 二重に返事をしないよう、どちらかを押したら両方とも押せなくする
  const [isAnswered, setIsAnswered] = useState(false);

  function answer(callback: () => void) {
    if (isAnswered) {
      return;
    }
    setIsAnswered(true);
    callback();
  }

  return (
    <section
      data-testid="application-confirmation"
      className="my-2 rounded-lg border border-gray-300 p-4"
    >
      <h2 className="mb-3 font-bold">申請内容の確認</h2>
      <dl className="mb-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        {items.map((item) => (
          <div key={item.label} className="contents">
            <dt className="text-gray-500">{item.label}</dt>
            <dd>{item.value}</dd>
          </div>
        ))}
      </dl>
      <div className="flex gap-2">
        <button
          type="button"
          disabled={isAnswered}
          onClick={() => answer(onApprove)}
          className="rounded bg-blue-600 px-4 py-2 text-white disabled:bg-gray-400"
        >
          この内容で申請する
        </button>
        <button
          type="button"
          disabled={isAnswered}
          onClick={() => answer(onRevise)}
          className="rounded border border-gray-300 px-4 py-2 disabled:text-gray-400"
        >
          修正する
        </button>
      </div>
    </section>
  );
}
