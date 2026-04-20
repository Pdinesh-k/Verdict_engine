"use client";
import {
  Area, AreaChart, CartesianGrid, Legend,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { ChartPoint, SimulationResult } from "@/types";

interface Props {
  result: SimulationResult;
}

function formatValue(v: number) {
  if (Math.abs(v) >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`;
  if (Math.abs(v) >= 1_000) return `${(v / 1_000).toFixed(0)}K`;
  return v.toFixed(0);
}

export function RiskChart({ result }: Props) {
  const data = result.chart_data;
  if (!data?.length) return null;

  return (
    <div className="bg-card border border-border rounded-2xl p-6">
      <h3 className="text-base font-semibold text-white mb-1">10-Year Projection</h3>
      <p className="text-xs text-zinc-500 mb-5">{result.summary}</p>

      <ResponsiveContainer width="100%" height={260}>
        <AreaChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="gradP90" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#10b981" stopOpacity={0.02} />
            </linearGradient>
            <linearGradient id="gradBase" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#6366f1" stopOpacity={0.02} />
            </linearGradient>
            <linearGradient id="gradP10" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#242428" />
          <XAxis dataKey="year" tick={{ fill: "#52525b", fontSize: 11 }} tickFormatter={(v) => `Yr ${v}`} />
          <YAxis tick={{ fill: "#52525b", fontSize: 11 }} tickFormatter={formatValue} />
          <Tooltip
            contentStyle={{ background: "#141418", border: "1px solid #242428", borderRadius: 8 }}
            labelStyle={{ color: "#a1a1aa" }}
            formatter={(v: number, name: string) => [formatValue(v), name]}
          />
          <Legend wrapperStyle={{ fontSize: 12, color: "#a1a1aa" }} />
          <Area type="monotone" dataKey="p90" name="P90 Best-Case" stroke="#10b981" fill="url(#gradP90)" strokeWidth={2} />
          <Area type="monotone" dataKey="base" name="Base Case" stroke="#6366f1" fill="url(#gradBase)" strokeWidth={2} />
          <Area type="monotone" dataKey="p10" name="P10 Worst-Case" stroke="#ef4444" fill="url(#gradP10)" strokeWidth={2} />
        </AreaChart>
      </ResponsiveContainer>

      {/* Metric cards */}
      <div className="grid grid-cols-3 gap-3 mt-5">
        {[
          { label: "Best Case (P90)", data: result.p90, color: "text-emerald-400", border: "border-emerald-500/20" },
          { label: "Base Case", data: result.base, color: "text-indigo-400", border: "border-indigo-500/20" },
          { label: "Worst Case (P10)", data: result.p10, color: "text-red-400", border: "border-red-500/20" },
        ].map(({ label, data, color, border }) => (
          <div key={label} className={`bg-zinc-900/60 border ${border} rounded-xl p-3`}>
            <p className={`text-xs font-semibold ${color} mb-2`}>{label}</p>
            {Object.entries(data as Record<string, unknown>).slice(0, 3).map(([k, v]) => (
              <div key={k} className="flex justify-between text-xs mb-1">
                <span className="text-zinc-500 truncate mr-1">{k.replace(/_/g, " ")}</span>
                <span className="text-zinc-200 font-mono">{typeof v === "number" ? formatValue(v) : String(v)}</span>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
