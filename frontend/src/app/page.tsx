"use client";
import { useDecisionEngine } from "@/hooks/useDecisionEngine";
import { DecisionInput } from "@/components/DecisionInput";
import { DynamicForm } from "@/components/DynamicForm";
import { LoadingSteps } from "@/components/LoadingSteps";
import { DebateStream } from "@/components/DebateStream";
import { RiskChart } from "@/components/RiskChart";
import { VerdictCard } from "@/components/VerdictCard";
import { Code2, ChevronDown, ChevronUp } from "lucide-react";
import { useState } from "react";

const BUSY_STEPS = ["intent", "coding", "executing", "retrying", "debate", "judging"] as const;

export default function Home() {
  const { state, submitQuery, submitForm, reset } = useDecisionEngine();
  const [showCode, setShowCode] = useState(false);

  const isBusy = BUSY_STEPS.includes(state.step as typeof BUSY_STEPS[number]);
  const hasDebate = state.debateRounds.length > 0;
  const hasSimulation = !!state.simulationResult;
  const isComplete = state.step === "complete";

  return (
    <main className="min-h-screen bg-surface">
      {/* Nav */}
      <nav className="border-b border-border px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center">
            <span className="text-white text-xs font-black">A</span>
          </div>
          <span className="font-semibold text-white text-sm">Adversarial Decision Engine</span>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-xs text-zinc-500">Powered by Gemini</span>
          {(state.step !== "idle") && (
            <button
              onClick={reset}
              className="text-xs text-zinc-500 hover:text-zinc-300 border border-border px-3 py-1.5 rounded-lg transition-colors"
            >
              New Decision
            </button>
          )}
        </div>
      </nav>

      <div className="max-w-3xl mx-auto px-6 py-12 space-y-8">

        {/* ── Idle: show hero + input ── */}
        {state.step === "idle" && (
          <DecisionInput onSubmit={submitQuery} disabled={false} />
        )}

        {/* ── Intent loading ── */}
        {isBusy && !hasDebate && !hasSimulation && (
          <div className="space-y-8">
            <div className="text-center">
              <p className="text-zinc-500 text-sm mb-1">Analysing</p>
              <h2 className="text-xl font-semibold text-white">&ldquo;{state.query}&rdquo;</h2>
            </div>
            <LoadingSteps currentStep={state.step} message={state.stepMessage} />
          </div>
        )}

        {/* ── Dynamic form ── */}
        {state.step === "form" && (
          <div className="space-y-4">
            <div className="text-center">
              <p className="text-zinc-500 text-sm">&ldquo;{state.query}&rdquo;</p>
            </div>
            <DynamicForm
              domain={state.domain}
              summary={state.summary}
              webContext={state.webContext}
              fields={state.formFields}
              onSubmit={submitForm}
            />
          </div>
        )}

        {/* ── Analysis in progress: loading + partial results ── */}
        {isBusy && (hasDebate || hasSimulation) && (
          <div className="space-y-8">
            <div className="text-center">
              <p className="text-zinc-500 text-sm mb-1">Analysing</p>
              <h2 className="text-xl font-semibold text-white">&ldquo;{state.query}&rdquo;</h2>
            </div>
            <LoadingSteps currentStep={state.step} message={state.stepMessage} />
            {hasSimulation && <RiskChart result={state.simulationResult!} />}
            {hasDebate && (
              <DebateStream
                rounds={state.debateRounds}
                activeRound={state.activeRound}
                currentStep={state.step}
              />
            )}
          </div>
        )}

        {/* ── Complete ── */}
        {isComplete && (
          <div className="space-y-8 animate-fade-in">
            <div className="text-center">
              <p className="text-zinc-500 text-sm mb-1">Decision analysed</p>
              <h2 className="text-xl font-semibold text-white">&ldquo;{state.query}&rdquo;</h2>
            </div>

            {state.verdict && <VerdictCard verdict={state.verdict} onReset={reset} />}

            {hasSimulation && <RiskChart result={state.simulationResult!} />}

            {/* Generated code (collapsible) */}
            {state.generatedCode && (
              <div className="bg-card border border-border rounded-2xl overflow-hidden">
                <button
                  className="w-full flex items-center justify-between px-5 py-4 text-sm text-zinc-400 hover:text-zinc-200 transition-colors"
                  onClick={() => setShowCode((p) => !p)}
                >
                  <span className="flex items-center gap-2">
                    <Code2 size={14} />
                    View generated simulation code
                  </span>
                  {showCode ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                </button>
                {showCode && (
                  <pre className="px-5 pb-5 text-xs text-zinc-400 font-mono overflow-x-auto bg-zinc-950/60 border-t border-border max-h-[400px] overflow-y-auto">
                    {state.generatedCode}
                  </pre>
                )}
              </div>
            )}

            <DebateStream
              rounds={state.debateRounds}
              activeRound={0}
              currentStep="complete"
            />
          </div>
        )}

        {/* ── Error ── */}
        {state.step === "error" && (
          <div className="text-center space-y-4">
            <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-6">
              <p className="text-red-400 font-semibold mb-2">Something went wrong</p>
              <p className="text-zinc-400 text-sm">{state.error}</p>
            </div>
            <button
              onClick={reset}
              className="text-sm text-indigo-400 hover:text-indigo-300 underline"
            >
              Try again
            </button>
          </div>
        )}
      </div>
    </main>
  );
}
