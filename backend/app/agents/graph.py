"""
LangGraph orchestration for the full analysis pipeline.
Two entry-points:
  1. run_intent(query, send)          — Phase 1: returns IntentResult
  2. run_analysis(state_init, send)   — Phase 2: coder → executor → debate → judge
"""

import asyncio
import logging
from typing import Dict, Any, List, Callable
from langgraph.graph import StateGraph, END

from .state import AgentState
from .intent_agent import run_intent_agent
from .coder_agent import run_coder_agent
from .debate_agents import run_debate
from .judge_agent import run_judge_agent
from ..models.schemas import IntentResult, FormField
from ..config import settings

logger = logging.getLogger(__name__)


# ── Node functions ──────────────────────────────────────────────────────────

async def coder_node(state: AgentState) -> AgentState:
    result = await run_coder_agent(
        query=state["query"],
        domain=state["intent_domain"],
        fields=state["intent_fields"],
        user_inputs=state["user_inputs"],
        web_context=state.get("web_context", ""),
        send=state["send"],
    )
    return {**state, "execution_result": result, "code_retries": 0}


async def debate_node(state: AgentState) -> AgentState:
    rounds = await run_debate(
        query=state["query"],
        domain=state["intent_domain"],
        execution_result=state["execution_result"],
        session_id=state["session_id"],
        max_rounds=settings.max_debate_rounds,
        send=state["send"],
    )
    return {**state, "debate_rounds": rounds}


async def judge_node(state: AgentState) -> AgentState:
    verdict = await run_judge_agent(
        query=state["query"],
        execution_result=state["execution_result"],
        debate_rounds=state["debate_rounds"],
        send=state["send"],
    )
    return {**state, "verdict": verdict}


# ── Build the analysis graph ────────────────────────────────────────────────

def build_analysis_graph() -> StateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("coder", coder_node)
    graph.add_node("debate", debate_node)
    graph.add_node("judge", judge_node)

    graph.set_entry_point("coder")
    graph.add_edge("coder", "debate")
    graph.add_edge("debate", "judge")
    graph.add_edge("judge", END)

    return graph.compile()


_analysis_graph = None


def get_analysis_graph():
    global _analysis_graph
    if _analysis_graph is None:
        _analysis_graph = build_analysis_graph()
    return _analysis_graph


# ── Public API ──────────────────────────────────────────────────────────────

async def run_intent(query: str, send: Callable) -> IntentResult:
    return await run_intent_agent(query, send)


async def run_analysis(
    query: str,
    session_id: str,
    intent_domain: str,
    intent_summary: str,
    intent_fields: List[FormField],
    web_context: str,
    user_inputs: Dict[str, Any],
    send: Callable,
):
    graph = get_analysis_graph()
    initial_state: AgentState = {
        "query": query,
        "session_id": session_id,
        "send": send,
        "intent_domain": intent_domain,
        "intent_summary": intent_summary,
        "intent_fields": intent_fields,
        "web_context": web_context,
        "user_inputs": user_inputs,
        "generated_code": "",
        "execution_result": None,
        "code_retries": 0,
        "debate_rounds": [],
        "current_round": 0,
        "verdict": None,
        "error": None,
    }
    await graph.ainvoke(initial_state)
