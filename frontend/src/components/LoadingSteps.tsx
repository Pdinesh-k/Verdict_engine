"use client";
import { Check, Loader2 } from "lucide-react";
import { AppStep } from "@/types";
import clsx from "clsx";

const STEPS: { id: AppStep; label: string }[] = [
  { id: "intent", label: "Intent Analysis" },
  { id: "coding", label: "Writing Simulation" },
  { id: "executing", label: "Running Math" },
  { id: "debate", label: "Adversarial Debate" },
  { id: "judging", label: "Synthesising Verdict" },
];

const STEP_ORDER: AppStep[] = ["intent", "form", "coding", "executing", "retrying", "debate", "judging", "complete"];

function stepIndex(step: AppStep) {
  return STEP_ORDER.indexOf(step);
}

interface Props {
  currentStep: AppStep;
  message: string;
}

export function LoadingSteps({ currentStep, message }: Props) {
  const currentIdx = stepIndex(currentStep);

  return (
    <div className="w-full max-w-lg mx-auto">
      <div className="space-y-3">
        {STEPS.map((s) => {
          const sIdx = stepIndex(s.id);
          const isDone = currentIdx > sIdx + 1;
          const isActive = Math.abs(currentIdx - sIdx) <= 1 && currentIdx >= sIdx;
          const isPending = currentIdx < sIdx;

          return (
            <div
              key={s.id}
              className={clsx(
                "flex items-center gap-3 px-4 py-3 rounded-xl border transition-all duration-300",
                isDone && "border-emerald-500/20 bg-emerald-500/5",
                isActive && "border-indigo-500/40 bg-indigo-500/10",
                isPending && "border-border bg-transparent opacity-40"
              )}
            >
              <div className={clsx(
                "w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0",
                isDone && "bg-emerald-500",
                isActive && "bg-indigo-500",
                isPending && "bg-zinc-700"
              )}>
                {isDone ? (
                  <Check size={12} className="text-white" />
                ) : isActive ? (
                  <Loader2 size={12} className="text-white animate-spin" />
                ) : (
                  <span className="w-2 h-2 rounded-full bg-zinc-500" />
                )}
              </div>
              <span className={clsx(
                "text-sm font-medium",
                isDone && "text-emerald-400",
                isActive && "text-indigo-300",
                isPending && "text-zinc-600"
              )}>
                {s.label}
              </span>
            </div>
          );
        })}
      </div>
      {message && (
        <p className="text-center text-zinc-400 text-sm mt-4 animate-pulse-slow">{message}</p>
      )}
    </div>
  );
}
