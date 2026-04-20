"use client";
import { Verdict, RiskLevel } from "@/types";
import { CheckCircle2, XCircle, AlertCircle, ChevronRight, RotateCcw } from "lucide-react";
import clsx from "clsx";

const RISK_COLORS: Record<RiskLevel, string> = {
  LOW: "text-emerald-400 bg-emerald-500/10 border-emerald-500/30",
  MEDIUM: "text-yellow-400 bg-yellow-500/10 border-yellow-500/30",
  HIGH: "text-orange-400 bg-orange-500/10 border-orange-500/30",
  CRITICAL: "text-red-400 bg-red-500/10 border-red-500/30",
};

const DECISION_CONFIG = {
  GO: {
    icon: CheckCircle2,
    color: "text-emerald-400",
    bg: "bg-emerald-500/10",
    border: "border-emerald-500/30",
    glow: "glow-green",
    label: "GO",
  },
  "NO-GO": {
    icon: XCircle,
    color: "text-red-400",
    bg: "bg-red-500/10",
    border: "border-red-500/30",
    glow: "glow-red",
    label: "NO-GO",
  },
  CONDITIONAL: {
    icon: AlertCircle,
    color: "text-yellow-400",
    bg: "bg-yellow-500/10",
    border: "border-yellow-500/30",
    glow: "",
    label: "CONDITIONAL",
  },
};

interface Props {
  verdict: Verdict;
  onReset: () => void;
}

export function VerdictCard({ verdict, onReset }: Props) {
  const cfg = DECISION_CONFIG[verdict.decision];
  const Icon = cfg.icon;
  const confidence = Math.round(verdict.confidence * 100);

  return (
    <div className={clsx("w-full bg-card border rounded-2xl p-6 animate-slide-up", cfg.border, cfg.glow)}>
      {/* Header */}
      <div className="flex items-start justify-between mb-5">
        <div className="flex items-center gap-3">
          <div className={clsx("w-12 h-12 rounded-2xl flex items-center justify-center", cfg.bg)}>
            <Icon size={24} className={cfg.color} />
          </div>
          <div>
            <p className="text-xs text-zinc-500 mb-0.5">Final Verdict</p>
            <h2 className={clsx("text-3xl font-black tracking-tight", cfg.color)}>{cfg.label}</h2>
          </div>
        </div>
        <div className="text-right">
          <p className="text-xs text-zinc-500 mb-1">Confidence</p>
          <div className="flex items-center gap-2">
            <div className="w-24 h-2 bg-zinc-800 rounded-full overflow-hidden">
              <div
                className={clsx("h-full rounded-full transition-all", cfg.color.replace("text-", "bg-"))}
                style={{ width: `${confidence}%` }}
              />
            </div>
            <span className={clsx("text-sm font-bold", cfg.color)}>{confidence}%</span>
          </div>
        </div>
      </div>

      {/* Headline */}
      <p className="text-white font-semibold text-lg mb-2">{verdict.headline}</p>
      <p className="text-zinc-400 text-sm leading-relaxed mb-5">{verdict.reasoning}</p>

      {/* Risk badge */}
      <div className="flex items-center gap-2 mb-5">
        <span className={clsx("text-xs font-semibold px-3 py-1 rounded-full border", RISK_COLORS[verdict.risk_level])}>
          {verdict.risk_level} RISK
        </span>
        {verdict.timeline && (
          <span className="text-xs text-zinc-500 bg-zinc-800 px-3 py-1 rounded-full border border-border">
            {verdict.timeline}
          </span>
        )}
      </div>

      {/* Factors grid */}
      <div className="grid grid-cols-2 gap-4 mb-5">
        <div>
          <p className="text-xs font-semibold text-emerald-400 mb-2 uppercase tracking-wider">For</p>
          <ul className="space-y-1.5">
            {verdict.factors_for.map((f, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-zinc-300">
                <ChevronRight size={12} className="text-emerald-500 mt-0.5 flex-shrink-0" />
                {f}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="text-xs font-semibold text-red-400 mb-2 uppercase tracking-wider">Against</p>
          <ul className="space-y-1.5">
            {verdict.factors_against.map((f, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-zinc-300">
                <ChevronRight size={12} className="text-red-500 mt-0.5 flex-shrink-0" />
                {f}
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Recommendations */}
      {verdict.recommendations.length > 0 && (
        <div className="bg-zinc-900/60 border border-border rounded-xl p-4 mb-5">
          <p className="text-xs font-semibold text-indigo-400 mb-2 uppercase tracking-wider">Action Plan</p>
          <ol className="space-y-1.5">
            {verdict.recommendations.map((r, i) => (
              <li key={i} className="flex items-start gap-2 text-xs text-zinc-300">
                <span className="text-indigo-400 font-mono font-bold flex-shrink-0">{i + 1}.</span>
                {r}
              </li>
            ))}
          </ol>
        </div>
      )}

      <button
        onClick={onReset}
        className="flex items-center gap-2 text-xs text-zinc-500 hover:text-zinc-300 transition-colors"
      >
        <RotateCcw size={12} />
        Analyse another decision
      </button>
    </div>
  );
}
