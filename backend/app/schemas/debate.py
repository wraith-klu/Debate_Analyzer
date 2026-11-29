"""
Pydantic schemas defining the data contracts for the Debate Analyzer system.
Includes WebSocket message envelopes, sentence-level analysis,
fallacy detections, inter-claim NLI links, and turn-end LLM rubrics.
"""
from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field
import time


class Speaker(str):
    DEBATER_1 = "debater_1"
    DEBATER_2 = "debater_2"


class ComponentClassification(BaseModel):
    label: Literal["Claim", "Premise", "Neither"]
    confidence: float = Field(..., ge=0.0, le=1.0)
    probabilities: Dict[str, float] = Field(default_factory=dict)


class FallacyDetection(BaseModel):
    has_fallacy: bool
    fallacy_type: str = "None"
    confidence: float = Field(..., ge=0.0, le=1.0)
    explanation: Optional[str] = None


class NLILink(BaseModel):
    source_claim_id: str
    target_claim_id: str
    relation: Literal["ATTACK", "SUPPORT", "NEUTRAL"]
    confidence: float = Field(..., ge=0.0, le=1.0)


class SentenceEvaluationDetail(BaseModel):
    rating: int = Field(default=7, ge=1, le=10, description="Sentence quality rating out of 10")
    rating_label: str = Field(default="Valid Contribution", description="Short qualitative assessment tag")
    fact_check: str = Field(default="Factual context verified.", description="Explanation of real-world facts or empirical data")
    critique: str = Field(default="Logical continuity holds.", description="Explanation of false assumptions, flaws, or weaknesses")


class AnalyzedSentence(BaseModel):
    sentence_id: str
    speaker_id: str
    turn_id: str
    text: str
    start_time: float
    end_time: float
    component: ComponentClassification
    fallacy: FallacyDetection
    links: List[NLILink] = Field(default_factory=list)
    evaluation: Optional[SentenceEvaluationDetail] = None
    timestamp: float = Field(default_factory=time.time)


class DebateSetupRequest(BaseModel):
    topic: str = Field(..., description="Topic of the debate or discussion")
    team_a_name: str = Field(default="Team A (Affirmative)", description="Name/Label of Team A")
    team_a_speaker: str = Field(default="Speaker 1", description="Debater name for Team A")
    team_b_name: str = Field(default="Team B (Negative)", description="Name/Label of Team B")
    team_b_speaker: str = Field(default="Speaker 2", description="Debater name for Team B")


class RubricCategoryScore(BaseModel):
    score: int = Field(..., ge=1, le=5, description="1 to 5 rubric rating")
    feedback: str = Field(..., description="Actionable rationale for this score")


class TurnRubricEvaluation(BaseModel):
    turn_id: str
    speaker_id: str
    clarity: RubricCategoryScore
    evidence: RubricCategoryScore
    logic: RubricCategoryScore
    rebuttal: RubricCategoryScore
    total_score: float = Field(..., description="Composite turn score out of 20")
    key_vulnerabilities: List[str] = Field(default_factory=list)
    summary: str
    latency_ms: float = 0.0


class TurnSummary(BaseModel):
    turn_id: str
    speaker_id: str
    start_time: float
    end_time: float
    duration_seconds: float
    sentence_count: int
    claims_count: int
    premises_count: int
    fallacies_count: int
    evaluation: Optional[TurnRubricEvaluation] = None


class WSMessage(BaseModel):
    type: Literal[
        "transcript_chunk",
        "sentence_analyzed",
        "turn_ended",
        "rubric_ready",
        "analysis_ready",
        "debate_state_sync",
        "error"
    ]
    payload: Dict[str, Any]
    timestamp: float = Field(default_factory=time.time)
