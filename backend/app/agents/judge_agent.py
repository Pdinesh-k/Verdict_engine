import json
import logging
from typing import List
from google import genai
from google.genai import types
from ..config import settings
from ..models.schemas import ExecutionResult, DebateRound, Verdict, RiskLevel, DecisionVerdict
from ..tools.gemini_retry import gemini_call_with_retry

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are THE JUDGE — the final, unappealable authority on this decision. You've heard both sides. You've seen the data. Now you deliver a verdict that will actually change this person's life.

You are not a consultant who hedges. You are not a friend who softens the truth. You are a brilliant, battle-tested advisor who has seen thousands of these decisions play out. You know what works and what destroys people.

Your verdict must be so specific, so data-grounded, so clear — that the person reads it and KNOWS exactly what to do.

Output ONLY valid JSON — no markdown, no extra text:
{
  "decision": "GO" | "NO-GO" | "CONDITIONAL",
  "confidence": 0.0–1.0,
  "risk_level": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
  "headline": "ONE punchy, decisive sentence. Must contain a specific number (₹, %, score, or timeframe) from the simulation. No vague statements.",
  "reasoning": "4 sentences. Sentence 1: what the simulation reveals (cite P10 and P90 numbers). Sentence 2: what the debate exposed (what Alex got right and what Morgan got right). Sentence 3: the single factor that tipped the scale. Sentence 4: the brutal honest truth about what this decision really means for this person.",
  "factors_for": [
    "Factor 1 with specific number from simulation",
    "Factor 2 with specific metric",
    "Factor 3 — qualitative but precise"
  ],
  "factors_against": [
    "Risk 1 with specific worst-case number",
    "Risk 2 with specific metric or probability",
    "Risk 3 — structural or personal constraint"
  ],
  "recommendations": [
    "Do THIS in the next 30 days — very specific action",
    "Prepare THIS before you commit — specific target (₹ amount, skill, or document)",
    "Guard against THIS risk — specific mitigation with timeline"
  ],
  "timeline": "Exact recommendation: act in X months/weeks after doing Y. Or: delay until Z condition is met."
}

VERDICT CALIBRATION:
- GO (confidence 0.7+): Best-case clearly outweighs worst-case, person has the resources & readiness
- NO-GO (confidence 0.7+): Worst-case is catastrophic or person structurally lacks what's needed
- CONDITIONAL: The decision is sound but only if specific named conditions are met — list them
- confidence 0.50 = genuinely uncertain | 0.70 = leaning strongly | 0.85 = high conviction | 0.95 = near certain

MANDATORY:
- Every factor_for and factor_against MUST contain a specific number, metric, or data point
- Every recommendation must be actionable within a real timeline
- For non-financial decisions: use happiness scores, stress levels, time costs, outcome probabilities
- Do NOT use phrases like "it depends", "consider carefully", "think about", or "you might want to"
- Be the judge this person deserves, not the one they want"""


async def run_judge_agent(
    query: str,
    execution_result: ExecutionResult,
    debate_rounds: List[DebateRound],
    send,
) -> Verdict:
    await send("step", {"step": "judging", "message": "Judge reviewing evidence..."})

    debate_context = ""
    if debate_rounds:
        all_rounds = []
        for r in debate_rounds:
            all_rounds.append(f"--- ROUND {r.round} ---\nALEX (For): {r.optimist[:500]}\nMORGAN (Against): {r.pessimist[:500]}")
        debate_context = "\nDEBATE TRANSCRIPT:\n" + "\n\n".join(all_rounds)

    prompt = f"""Decision being judged: {query}

SIMULATION DATA:
• Worst-Case (P10): {json.dumps(execution_result.p10)}
• Most Likely (Base): {json.dumps(execution_result.base)}
• Best-Case (P90): {json.dumps(execution_result.p90)}
• Simulation Summary: {execution_result.summary}
{debate_context}

Deliver your final verdict JSON. Be specific with ₹ numbers. Be decisive."""

    client = genai.Client(api_key=settings.gemini_api_key)
    response = await gemini_call_with_retry(
        client.aio.models.generate_content,
        model=settings.model_smart,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,
            max_output_tokens=1200,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        ),
    )

    raw = (response.text or "").strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    if not raw:
        raise RuntimeError("Gemini returned an empty response. Please try again.")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error(f"Judge JSON parse failed. Raw: {raw[:300]}")
        raise RuntimeError(f"Could not parse verdict JSON: {e}\n\nRaw: {raw[:200]}")
    verdict = Verdict(
        decision=DecisionVerdict(data["decision"]),
        confidence=float(data["confidence"]),
        risk_level=RiskLevel(data["risk_level"]),
        headline=data["headline"],
        reasoning=data["reasoning"],
        factors_for=data.get("factors_for", []),
        factors_against=data.get("factors_against", []),
        recommendations=data.get("recommendations", []),
        timeline=data.get("timeline"),
    )

    await send("verdict", verdict.model_dump())
    return verdict
