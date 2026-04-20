from pydantic import BaseModel, Field, model_validator
from typing import List, Dict, Any, Optional
from enum import Enum


class FieldType(str, Enum):
    NUMBER = "number"
    TEXT = "text"
    SELECT = "select"
    SLIDER = "slider"


class FormField(BaseModel):
    id: str
    label: str
    type: FieldType
    placeholder: str = ""
    unit: str = ""
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    options: Optional[List[str]] = None
    required: bool = True
    hint: str = ""

    @model_validator(mode="before")
    @classmethod
    def coerce_nulls(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Gemini sometimes returns null for optional string fields — coerce to defaults
            for str_field, default in [("placeholder", ""), ("unit", ""), ("hint", "")]:
                if data.get(str_field) is None:
                    data[str_field] = default
        return data


class IntentResult(BaseModel):
    domain: str
    summary: str
    fields: List[FormField]


class ChartPoint(BaseModel):
    year: int
    p10: float
    p90: float
    base: float
    label: str = ""


class ExecutionResult(BaseModel):
    p10: Dict[str, Any]
    p90: Dict[str, Any]
    base: Dict[str, Any]
    summary: str
    chart_data: List[ChartPoint]
    error: Optional[str] = None


class DebateRound(BaseModel):
    round: int
    optimist: str
    pessimist: str
    optimist_sources: List[str] = []
    pessimist_sources: List[str] = []


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DecisionVerdict(str, Enum):
    GO = "GO"
    NO_GO = "NO-GO"
    CONDITIONAL = "CONDITIONAL"


class Verdict(BaseModel):
    decision: DecisionVerdict
    confidence: float = Field(ge=0.0, le=1.0)
    risk_level: RiskLevel
    headline: str
    reasoning: str
    factors_for: List[str]
    factors_against: List[str]
    recommendations: List[str]
    timeline: Optional[str] = None


# WebSocket message envelope
class WSMessage(BaseModel):
    type: str
    payload: Dict[str, Any] = {}
