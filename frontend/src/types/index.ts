export type FieldType = "number" | "text" | "select" | "slider";

export interface FormField {
  id: string;
  label: string;
  type: FieldType;
  placeholder?: string;
  unit?: string;
  min?: number;
  max?: number;
  step?: number;
  options?: string[];
  required?: boolean;
  hint?: string;
}

export interface ChartPoint {
  year: number;
  p10: number;
  p90: number;
  base: number;
  label: string;
}

export interface SimulationResult {
  p10: Record<string, unknown>;
  p90: Record<string, unknown>;
  base: Record<string, unknown>;
  summary: string;
  chart_data: ChartPoint[];
}

export interface DebateRound {
  round: number;
  optimist: string;
  pessimist: string;
  optimist_sources: string[];
  pessimist_sources: string[];
}

export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type DecisionVerdict = "GO" | "NO-GO" | "CONDITIONAL";

export interface Verdict {
  decision: DecisionVerdict;
  confidence: number;
  risk_level: RiskLevel;
  headline: string;
  reasoning: string;
  factors_for: string[];
  factors_against: string[];
  recommendations: string[];
  timeline?: string;
}

export type AppStep =
  | "idle"
  | "intent"
  | "form"
  | "coding"
  | "executing"
  | "retrying"
  | "debate"
  | "judging"
  | "complete"
  | "error";

export interface EngineState {
  step: AppStep;
  stepMessage: string;
  query: string;
  domain: string;
  summary: string;
  webContext: string;
  formFields: FormField[];
  simulationResult: SimulationResult | null;
  generatedCode: string;
  debateRounds: DebateRound[];
  activeRound: number;
  verdict: Verdict | null;
  error: string | null;
}
