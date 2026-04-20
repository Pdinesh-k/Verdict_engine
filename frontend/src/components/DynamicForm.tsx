"use client";
import { useState, useEffect } from "react";
import { FormField } from "@/types";
import { ArrowRight, Info, Globe } from "lucide-react";
import clsx from "clsx";

interface Props {
  domain: string;
  summary: string;
  webContext?: string;
  fields: FormField[];
  onSubmit: (inputs: Record<string, unknown>) => void;
}

function getSliderDefault(f: FormField): string {
  // Use midpoint so slider is visually centred and button is never blocked
  const min = f.min ?? 0;
  const max = f.max ?? 100;
  return String(Math.round((min + max) / 2));
}

function buildInitialValues(fields: FormField[]): Record<string, string> {
  const init: Record<string, string> = {};
  for (const f of fields) {
    if (f.type === "slider") init[f.id] = getSliderDefault(f);
    // number/text/select start empty so user must consciously fill them
  }
  return init;
}

export function DynamicForm({ domain, summary, webContext, fields, onSubmit }: Props) {
  const [values, setValues] = useState<Record<string, string>>(() => buildInitialValues(fields));

  // Re-init if fields change (new query)
  useEffect(() => {
    setValues(buildInitialValues(fields));
  }, [fields]);

  const set = (id: string, val: string) => setValues((v) => ({ ...v, [id]: val }));

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const coerced: Record<string, unknown> = {};
    for (const f of fields) {
      const raw = values[f.id] ?? "";
      coerced[f.id] = (f.type === "number" || f.type === "slider") ? (parseFloat(raw) || 0) : raw;
    }
    onSubmit(coerced);
  };

  // Sliders always have a value (initialized above), so only block on empty text/number/select
  const allFilled = fields.every((f) => {
    if (!f.required) return true;
    if (f.type === "slider") return true; // always initialized
    return (values[f.id] ?? "").trim() !== "";
  });

  return (
    <div className="w-full max-w-2xl mx-auto animate-slide-up">
      <div className="mb-6">
        <span className="text-xs font-semibold text-indigo-400 uppercase tracking-widest">{domain}</span>
        <h2 className="text-2xl font-bold text-white mt-1">Just a few personal details</h2>
        <p className="text-zinc-400 text-sm mt-1">{summary}</p>
      </div>

      {/* Web research badge */}
      {webContext && (
        <div className="mb-5 bg-indigo-500/5 border border-indigo-500/20 rounded-xl p-4">
          <div className="flex items-center gap-2 mb-1">
            <Globe size={13} className="text-indigo-400" />
            <span className="text-xs font-semibold text-indigo-400 uppercase tracking-wider">Already researched for you</span>
          </div>
          <p className="text-xs text-zinc-400 leading-relaxed line-clamp-3">{webContext}</p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        {fields.map((field) => (
          <div key={field.id} className="bg-card border border-border rounded-xl p-4">
            <div className="flex items-start justify-between mb-1">
              <label className="text-sm font-medium text-gray-200">
                {field.label}
                {field.required && <span className="text-red-400 ml-1">*</span>}
              </label>
              {field.unit && (
                <span className="text-xs text-zinc-500 bg-zinc-800 px-2 py-0.5 rounded">{field.unit}</span>
              )}
            </div>

            {field.hint && (
              <p className="text-xs text-zinc-500 mb-2 flex items-center gap-1.5">
                <Info size={11} className="flex-shrink-0" />
                {field.hint}
              </p>
            )}

            {field.type === "select" && field.options ? (
              <select
                value={values[field.id] ?? ""}
                onChange={(e) => set(field.id, e.target.value)}
                className="w-full bg-zinc-900 border border-border rounded-lg px-3 py-2 text-sm text-gray-200 outline-none focus:border-indigo-500 transition-colors"
                required={field.required}
              >
                <option value="">Select an option...</option>
                {field.options.map((o) => (
                  <option key={o} value={o}>{o}</option>
                ))}
              </select>

            ) : field.type === "slider" ? (
              <div className="space-y-2">
                <input
                  type="range"
                  min={field.min ?? 0}
                  max={field.max ?? 100}
                  step={field.step ?? 1}
                  value={values[field.id] ?? getSliderDefault(field)}
                  onChange={(e) => set(field.id, e.target.value)}
                  className="w-full accent-indigo-500 cursor-pointer"
                />
                <div className="flex justify-between text-xs">
                  <span className="text-zinc-600">{field.min ?? 0}{field.unit ? ` ${field.unit}` : ""}</span>
                  <span className="text-indigo-400 font-semibold">
                    {values[field.id] ?? getSliderDefault(field)}{field.unit ? ` ${field.unit}` : ""}
                  </span>
                  <span className="text-zinc-600">{field.max ?? 100}{field.unit ? ` ${field.unit}` : ""}</span>
                </div>
              </div>

            ) : (
              <input
                type={field.type === "number" ? "number" : "text"}
                value={values[field.id] ?? ""}
                onChange={(e) => set(field.id, e.target.value)}
                placeholder={field.placeholder || (field.type === "number" ? "0" : "Type here...")}
                step="any"
                required={field.required}
                className="w-full bg-zinc-900 border border-border rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-zinc-600 outline-none focus:border-indigo-500 transition-colors"
              />
            )}
          </div>
        ))}

        <button
          type="submit"
          disabled={!allFilled}
          className={clsx(
            "w-full flex items-center justify-center gap-2 py-3.5 rounded-xl font-semibold text-sm transition-all",
            allFilled
              ? "bg-indigo-600 hover:bg-indigo-500 text-white cursor-pointer"
              : "bg-zinc-800 text-zinc-500 cursor-not-allowed opacity-60"
          )}
        >
          Run Simulation & Start Debate
          <ArrowRight size={16} />
        </button>
      </form>
    </div>
  );
}
