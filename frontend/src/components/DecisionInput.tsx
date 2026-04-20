"use client";
import { useState, useRef, KeyboardEvent } from "react";
import { Send, Sparkles } from "lucide-react";

const EXAMPLES = [
  "Should I move to London for a Master's degree?",
  "Should I buy a house or keep renting in 2026?",
  "Should I quit my job and start a startup?",
  "Should I invest ₹20L in gold or the stock market?",
  "Should I adopt a dog given my current lifestyle?",
];

interface Props {
  onSubmit: (query: string) => void;
  disabled?: boolean;
}

export function DecisionInput({ onSubmit, disabled }: Props) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const submit = () => {
    const q = value.trim();
    if (q) onSubmit(q);
  };

  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto">
      {/* Hero */}
      <div className="text-center mb-10">
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-sm mb-6">
          <Sparkles size={14} />
          Powered by Gemini · Dynamic AI · Adversarial Reasoning
        </div>
        <h1 className="text-5xl font-bold mb-4 leading-tight">
          <span className="gradient-text">Should You?</span>
        </h1>
        <p className="text-zinc-400 text-lg max-w-xl mx-auto">
          Describe any life decision. The engine writes its own math, runs two AI debaters against each other, and delivers a verdict.
        </p>
      </div>

      {/* Input box */}
      <div className="relative bg-card border border-border rounded-2xl p-1 focus-within:border-indigo-500/60 transition-colors">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={onKey}
          disabled={disabled}
          placeholder="What decision are you wrestling with?"
          rows={3}
          className="w-full bg-transparent text-gray-100 placeholder-zinc-600 px-4 pt-4 pb-2 text-base resize-none outline-none"
        />
        <div className="flex items-center justify-between px-4 pb-3">
          <span className="text-zinc-600 text-xs">Press Enter to analyse · Shift+Enter for new line</span>
          <button
            onClick={submit}
            disabled={!value.trim() || disabled}
            className="flex items-center gap-2 px-5 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium rounded-xl transition-colors"
          >
            <Send size={14} />
            Analyse
          </button>
        </div>
      </div>

      {/* Example pills */}
      <div className="mt-5 flex flex-wrap gap-2 justify-center">
        {EXAMPLES.map((ex) => (
          <button
            key={ex}
            disabled={disabled}
            onClick={() => { setValue(ex); onSubmit(ex); }}
            className="px-3 py-1.5 text-xs text-zinc-400 border border-border rounded-full hover:border-indigo-500/50 hover:text-indigo-300 transition-colors disabled:opacity-40"
          >
            {ex}
          </button>
        ))}
      </div>
    </div>
  );
}
