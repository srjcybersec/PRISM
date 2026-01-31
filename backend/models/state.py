"""Agent state and memory models."""
from datetime import datetime
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field


class AgentState(str, Enum):
    OBSERVING = "observing"
    REASONING = "reasoning"
    DECIDING = "deciding"
    ACTING = "acting"
    LEARNING = "learning"
    IDLE = "idle"


class Hypothesis(BaseModel):
    """A competing hypothesis about a failure pattern."""
    hypothesis_id: str
    description: str
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_evidence: list[dict[str, Any]] = Field(default_factory=list)
    counter_evidence: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    
    # Explainability
    reasoning_chain: list[str] = Field(default_factory=list)
    
    def add_evidence(self, evidence_type: str, value: Any, supports: bool = True):
        """Add evidence for or against this hypothesis."""
        evidence = {
            "type": evidence_type,
            "value": value,
            "timestamp": datetime.utcnow().isoformat(),
            "supports": supports
        }
        if supports:
            self.supporting_evidence.append(evidence)
        else:
            self.counter_evidence.append(evidence)
        self.updated_at = datetime.utcnow()


class AgentMemory(BaseModel):
    """Agent's current state and memory."""
    agent_id: str = "payment_ops_manager_v1"
    current_state: AgentState = AgentState.IDLE
    current_cycle_id: Optional[str] = None
    
    # Active hypotheses
    active_hypotheses: list[Hypothesis] = Field(default_factory=list)
    
    # Recent patterns
    recent_patterns: list[dict[str, Any]] = Field(default_factory=list)
    
    # Current metrics snapshot
    current_metrics: dict[str, Any] = Field(default_factory=dict)
    
    # Decision history (last N decisions)
    recent_decisions: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    
    # Learning state
    learned_patterns: dict[str, Any] = Field(default_factory=dict)
    seasonal_memory: dict[str, Any] = Field(default_factory=dict)
    
    # KPI tracking
    kpi_history: list[dict[str, Any]] = Field(default_factory=list)
    
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    def add_hypothesis(self, hypothesis: Hypothesis):
        """Add a new hypothesis."""
        self.active_hypotheses.append(hypothesis)
        # Keep only top 10 by confidence
        self.active_hypotheses.sort(key=lambda h: h.confidence, reverse=True)
        self.active_hypotheses = self.active_hypotheses[:10]
        self.last_updated = datetime.utcnow()
    
    def get_top_hypothesis(self) -> Optional[Hypothesis]:
        """Get the highest confidence hypothesis."""
        if not self.active_hypotheses:
            return None
        return max(self.active_hypotheses, key=lambda h: h.confidence)
