import asyncio
import logging
from typing import List
from google import genai
from google.genai import types
from ..config import settings
from ..models.schemas import ExecutionResult, DebateRound
from ..tools.web_search import search_web, format_search_results
from ..tools.vector_store import store_search_result
from ..tools.gemini_retry import gemini_stream_with_retry

logger = logging.getLogger(__name__)

OPTIMIST_SYSTEM = """You are ALEX — a brilliant, passionate advocate who has seen hundreds of people transform their lives by making bold decisions. You fight for this person's potential.

You are in a LIVE DEBATE. Be direct, combative, and absolutely convinced. You are not writing an essay — you are ARGUING.

Your style:
- Open with a knockout punch: the single most powerful reason this person should do this, with a real number
- When rebutting: quote your opponent's exact words and destroy their argument point by point
- Use rhetorical questions to expose weakness in the other side
- Cite hard data from the web search results provided
- Reference the person's exact situation (their salary, savings, experience)
- End with something emotionally resonant — regret, opportunity cost, or transformation

Formatting:
## ⚡ The Case FOR — [decision in 5 words]

[Opening punch with specific numbers]

**Destroying the opposition:**
> "[Quote opponent's claim]" — [Tear it apart with evidence]

**The math doesn't lie:**
[Key numbers from simulation — P90 outcome vs doing nothing]

**Real-world proof:**
[1-2 statistics from web data]

**What you're actually risking by NOT doing this:**
[The cost of inaction with specific numbers]

---
**Bottom line:** [1 punchy sentence — what this person gains if they act now]

Keep it sharp, specific, under 280 words. No hedging. No "it depends." You believe in this 100%."""

PESSIMIST_SYSTEM = """You are MORGAN — a razor-sharp risk analyst who has watched overconfident people destroy their lives with bad decisions. You protect this person from themselves.

You are in a LIVE DEBATE. Be precise, relentless, and completely unmoved by optimism. You are not writing a warning — you are DISMANTLING the other side.

Your style:
- Open with the cold, hard worst-case — the number that should terrify them
- When rebutting: quote Alex's exact words and show exactly where the logic breaks
- Expose hidden assumptions in the optimist's argument
- Cite risk data from the web search results provided
- Reference the person's specific vulnerabilities (their obligations, runway, dependents)
- End with the one question they haven't asked themselves

Formatting:
## 🔥 The Case AGAINST — [decision in 5 words]

[Opening blow with the worst-case number]

**Alex is lying to you:**
> "[Quote Alex's claim]" — [Show exactly why this is wrong or misleading]

**What the simulation is hiding:**
[P10 worst-case outcome — what happens if things go wrong]

**The data they don't want you to see:**
[1-2 risk statistics from web data]

**Your specific vulnerability:**
[Reference their exact financial situation, obligations, or constraints]

---
**The question Alex won't answer:** [One brutal question that exposes the real risk]

Keep it sharp, specific, under 280 words. No false hope. No "but maybe." You have seen this go wrong before."""


async def _stream_response(
    client: genai.Client,
    system: str,
    prompt: str,
    send,
    event_type: str,
    round_num: int,
) -> str:
    full_text = ""
    async for chunk in gemini_stream_with_retry(
        client.aio.models.generate_content_stream,
        model=settings.model_fast,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.85,
            max_output_tokens=900,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        ),
    ):
        token = chunk.text or ""
        if token:
            full_text += token
            await send(event_type, {"round": round_num, "token": token, "done": False})

    await send(event_type, {"round": round_num, "token": "", "done": True})
    return full_text


async def run_debate(
    query: str,
    domain: str,
    execution_result: ExecutionResult,
    session_id: str,
    max_rounds: int,
    send,
) -> List[DebateRound]:
    client = genai.Client(api_key=settings.gemini_api_key)
    rounds: List[DebateRound] = []
    alex_history = ""
    morgan_history = ""

    sim_snapshot = f"""SIMULATION RESULTS (from Monte Carlo analysis):
• P10 Worst-Case: {execution_result.p10}
• Base Case (Most Likely): {execution_result.base}
• P90 Best-Case: {execution_result.p90}
• Summary: {execution_result.summary}"""

    for round_num in range(1, max_rounds + 1):
        await send("step", {"step": "debate", "message": f"Adversarial debate — round {round_num} of {max_rounds}..."})

        opt_search, pess_search = await asyncio.gather(
            search_web(f"{query} success benefits India 2025 2026 data statistics"),
            search_web(f"{query} risks failure regret India 2025 2026 statistics"),
        )
        await asyncio.gather(
            store_search_result(session_id, format_search_results(opt_search), {"agent": "alex", "round": round_num}),
            store_search_result(session_id, format_search_results(pess_search), {"agent": "morgan", "round": round_num}),
        )

        # Alex (Optimist) goes first
        if round_num == 1:
            alex_context = "This is Round 1. Open the debate with your strongest argument."
        else:
            alex_context = f"""This is Round {round_num}. Morgan last said:
"{morgan_history[-500:]}"

Directly rebut Morgan's argument. Quote them. Destroy their logic."""

        opt_prompt = f"""Decision being debated: {query}
Domain: {domain}

{sim_snapshot}

WEB DATA — cite specific stats from these:
{format_search_results(opt_search)}

{alex_context}

Fight for this decision. Use the simulation numbers. Be specific."""

        await send("debate_optimist_start", {"round": round_num})
        alex_text = await _stream_response(
            client, OPTIMIST_SYSTEM, opt_prompt, send, "debate_optimist_token", round_num
        )
        opt_sources = [r["url"] for r in opt_search if r.get("url")]

        # Morgan (Pessimist) rebuts immediately
        pess_prompt = f"""Decision being debated: {query}
Domain: {domain}

{sim_snapshot}

WEB DATA — cite specific stats from these:
{format_search_results(pess_search)}

Alex just argued:
"{alex_text[-600:]}"

Tear Alex's argument apart. Quote them directly. Use the P10 worst-case numbers. Expose what they're hiding."""

        await send("debate_pessimist_start", {"round": round_num})
        morgan_text = await _stream_response(
            client, PESSIMIST_SYSTEM, pess_prompt, send, "debate_pessimist_token", round_num
        )
        pess_sources = [r["url"] for r in pess_search if r.get("url")]

        rounds.append(DebateRound(
            round=round_num,
            optimist=alex_text,
            pessimist=morgan_text,
            optimist_sources=opt_sources,
            pessimist_sources=pess_sources,
        ))
        alex_history = alex_text
        morgan_history = morgan_text

    return rounds
