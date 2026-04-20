from typing import TypedDict, List, Dict, Any, Optional, Callable
from ..models.schemas import FormField, ExecutionResult, DebateRound, Verdict


class AgentState(TypedDict):
    # Core
    query: str
    session_id: str
    send: Callable  # async (type: str, payload: dict) -> None

    # Phase 1 — Intent
    intent_domain: str
    intent_summary: str
    intent_fields: List[FormField]
    web_context: str  # research gathered during intent phase

    # Phase 2 — User inputs (set after form submit)
    user_inputs: Dict[str, Any]

    # Phase 3 — Code
    generated_code: str
    execution_result: Optional[ExecutionResult]
    code_retries: int

    # Phase 4 — Debate
    debate_rounds: List[DebateRound]
    current_round: int

    # Phase 5 — Verdict
    verdict: Optional[Verdict]

    # Error
    error: Optional[str]
