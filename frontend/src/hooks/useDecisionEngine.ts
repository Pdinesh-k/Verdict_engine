"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  AppStep, DebateRound, EngineState, FormField,
  SimulationResult, Verdict,
} from "@/types";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

const initialState: EngineState = {
  step: "idle",
  stepMessage: "",
  query: "",
  domain: "",
  summary: "",
  webContext: "",
  formFields: [],
  simulationResult: null,
  generatedCode: "",
  debateRounds: [],
  activeRound: 0,
  verdict: null,
  error: null,
};

export function useDecisionEngine() {
  const [state, setState] = useState<EngineState>(initialState);
  const wsRef = useRef<WebSocket | null>(null);
  // streaming buffers keyed by round
  const optimistBuf = useRef<Record<number, string>>({});
  const pessimistBuf = useRef<Record<number, string>>({});

  const connect = useCallback(() => {
    const ws = new WebSocket(`${WS_URL}/ws`);
    wsRef.current = ws;

    ws.onmessage = (ev) => {
      const { type, payload } = JSON.parse(ev.data) as { type: string; payload: Record<string, unknown> };

      switch (type) {
        case "connected":
          break;

        case "step":
          setState((s) => ({ ...s, step: payload.step as AppStep, stepMessage: payload.message as string }));
          break;

        case "intent_result":
          setState((s) => ({
            ...s,
            step: "form",
            domain: payload.domain as string,
            summary: payload.summary as string,
            webContext: payload.web_context as string ?? "",
            formFields: payload.fields as FormField[],
          }));
          break;

        case "code_written":
          setState((s) => ({ ...s, generatedCode: payload.code as string }));
          break;

        case "simulation_result":
          setState((s) => ({ ...s, simulationResult: payload as unknown as SimulationResult }));
          break;

        case "debate_optimist_start": {
          const round = payload.round as number;
          optimistBuf.current[round] = "";
          setState((s) => ({
            ...s,
            activeRound: round,
            debateRounds: ensureRound(s.debateRounds, round),
          }));
          break;
        }

        case "debate_optimist_token": {
          const round = payload.round as number;
          const token = payload.token as string;
          const done = payload.done as boolean;
          optimistBuf.current[round] = (optimistBuf.current[round] ?? "") + token;
          const text = optimistBuf.current[round];
          setState((s) => ({
            ...s,
            debateRounds: s.debateRounds.map((r) =>
              r.round === round ? { ...r, optimist: text } : r
            ),
          }));
          break;
        }

        case "debate_pessimist_start": {
          const round = payload.round as number;
          pessimistBuf.current[round] = "";
          break;
        }

        case "debate_pessimist_token": {
          const round = payload.round as number;
          const token = payload.token as string;
          pessimistBuf.current[round] = (pessimistBuf.current[round] ?? "") + token;
          const text = pessimistBuf.current[round];
          setState((s) => ({
            ...s,
            debateRounds: s.debateRounds.map((r) =>
              r.round === round ? { ...r, pessimist: text } : r
            ),
          }));
          break;
        }

        case "verdict":
          setState((s) => ({
            ...s,
            step: "complete",
            verdict: payload as unknown as Verdict,
          }));
          break;

        case "complete":
          setState((s) => ({ ...s, step: "complete" }));
          break;

        case "error":
          setState((s) => ({ ...s, step: "error", error: payload.message as string }));
          break;
      }
    };

    ws.onerror = () => setState((s) => ({ ...s, step: "error", error: "WebSocket connection failed." }));
    ws.onclose = () => {};
  }, []);

  useEffect(() => {
    connect();
    return () => wsRef.current?.close();
  }, [connect]);

  const submitQuery = useCallback((query: string) => {
    optimistBuf.current = {};
    pessimistBuf.current = {};
    setState({ ...initialState, step: "intent", stepMessage: "Analysing your decision...", query });
    wsRef.current?.send(JSON.stringify({ type: "query", payload: { query } }));
  }, []);

  const submitForm = useCallback((inputs: Record<string, unknown>) => {
    setState((s) => ({ ...s, step: "coding", stepMessage: "Writing simulation..." }));
    wsRef.current?.send(JSON.stringify({ type: "form_submit", payload: { inputs } }));
  }, []);

  const reset = useCallback(() => {
    optimistBuf.current = {};
    pessimistBuf.current = {};
    setState(initialState);
    wsRef.current?.send(JSON.stringify({ type: "reset", payload: {} }));
  }, []);

  return { state, submitQuery, submitForm, reset };
}

function ensureRound(rounds: DebateRound[], round: number): DebateRound[] {
  if (rounds.some((r) => r.round === round)) return rounds;
  return [...rounds, { round, optimist: "", pessimist: "", optimist_sources: [], pessimist_sources: [] }];
}
