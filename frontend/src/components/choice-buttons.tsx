"use client";

import { useState } from "react";
import type { Choice } from "@/lib/choices";

type ChoiceButtonsProps = {
  choices: Choice[];
  disabled: boolean;
  onChoose: (message: string) => void;
};

export function ChoiceButtons({
  choices,
  disabled,
  onChoose,
}: ChoiceButtonsProps) {
  // 同じ選択肢で2回始まらないよう、どれかを押したらすべて押せなくする
  const [isChosen, setIsChosen] = useState(false);
  const isDisabled = disabled || isChosen;

  function choose(message: string) {
    if (isDisabled) {
      return;
    }
    setIsChosen(true);
    onChoose(message);
  }

  return (
    <div data-testid="choice-buttons" className="my-2 flex flex-col gap-2">
      {choices.map((choice) => (
        <button
          key={choice.message}
          type="button"
          disabled={isDisabled}
          onClick={() => choose(choice.message)}
          className="rounded-lg border border-gray-300 px-4 py-2 text-left hover:border-indigo-400 hover:bg-indigo-50 disabled:border-gray-200 disabled:bg-transparent disabled:text-gray-400"
        >
          <span className="block font-medium text-sm">{choice.label}</span>
          {choice.description && (
            <span className="mt-0.5 block text-gray-500 text-xs">
              {choice.description}
            </span>
          )}
        </button>
      ))}
    </div>
  );
}
