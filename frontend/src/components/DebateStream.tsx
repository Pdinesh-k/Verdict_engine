"use client";
import { DebateRound, AppStep } from "@/types";
import { TrendingUp, TrendingDown } from "lucide-react";
import clsx from "clsx";

interface Props {
  rounds: DebateRound[];
  activeRound: number;
  currentStep: AppStep;
}

export function DebateStream({ rounds, activeRound, currentStep }: Props) {
  if (!rounds.length) return null;

  return (
    <div className="w-full space-y-6">
      <div className="flex items-center gap-3 mb-2">
        <h2 className="text-lg font-semibold text-white">Adversarial Debate</h2>
        {currentStep === "debate" && (
          <span className="px-2 py-0.5 text-xs bg-indigo-500/20 text-indigo-300 rounded-full animate-pulse">
            Live
          </span>
        )}
      </div>

      {rounds.map((round) => (
        <div key={round.round} className="space-y-3 animate-fade-in">
          <p className="text-xs text-zinc-500 font-medium uppercase tracking-wider">
            Round {round.round}
          </p>

          {/* Optimist */}
          <div className="bg-card border border-emerald-500/20 rounded-2xl p-5 glow-green">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-7 h-7 rounded-full bg-emerald-500/20 flex items-center justify-center">
                <TrendingUp size={14} className="text-emerald-400" />
              </div>
              <span className="text-sm font-semibold text-emerald-400">The Optimist</span>
              <span className="ml-auto text-xs text-zinc-600">P90 Best-Case</span>
            </div>
            <p className={clsx(
              "text-sm text-zinc-300 leading-relaxed whitespace-pre-wrap",
              activeRound === round.round && !round.optimist.endsWith(".") && "typing-cursor"
            )}>
              {round.optimist || "…"}
            </p>
            {round.optimist_sources.filter(Boolean).length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {round.optimist_sources.filter(Boolean).slice(0, 3).map((src, i) => (
                  <a
                    key={i}
                    href={src}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs text-emerald-600 hover:text-emerald-400 underline truncate max-w-[180px]"
                  >
                    Source {i + 1}
                  </a>
                ))}
              </div>
            )}
          </div>

          {/* Pessimist */}
          {round.pessimist && (
            <div className="bg-card border border-red-500/20 rounded-2xl p-5 glow-red">
              <div className="flex items-center gap-2 mb-3">
                <div className="w-7 h-7 rounded-full bg-red-500/20 flex items-center justify-center">
                  <TrendingDown size={14} className="text-red-400" />
                </div>
                <span className="text-sm font-semibold text-red-400">The Pessimist</span>
                <span className="ml-auto text-xs text-zinc-600">P10 Worst-Case</span>
              </div>
              <p className={clsx(
                "text-sm text-zinc-300 leading-relaxed whitespace-pre-wrap",
                activeRound === round.round && !round.pessimist.endsWith(".") && "typing-cursor"
              )}>
                {round.pessimist}
              </p>
              {round.pessimist_sources.filter(Boolean).length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {round.pessimist_sources.filter(Boolean).slice(0, 3).map((src, i) => (
                    <a
                      key={i}
                      href={src}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-red-600 hover:text-red-400 underline truncate max-w-[180px]"
                    >
                      Source {i + 1}
                    </a>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
