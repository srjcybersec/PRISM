"""Decision and action models."""
from datetime import datetime
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field


class ActionType(str, Enum):
    ADJUST_RETRY_INTERVAL = "adjust_retry_interval"
    CHANGE_RETRY_LIMIT = "change_retry_limit"
    REROUTE_PSP = "reroute_psp"
    SUPPRESS_PATH = "suppress_path"
    DEGRADE_GRACEFULLY = "degrade_gracefully"
    ESCALATE_HUMAN = "escalate_human"
    NO_ACTION = "no_action"
    ROLLBACK = "rollback"


class ActionRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Decision(BaseModel):
    """A decision made by the agent."""
    decision_id: str
    cycle_id: str
    timestamp: datetime
    
    # Context
    triggered_by_pattern: Optional[str] = None
    primary_hypothesis_id: Optional[str] = None
    all_hypotheses: list[str] = Field(default_factory=list)
    
    # Decision
    selected_action: ActionType
    action_parameters: dict[str, Any] = Field(default_factory=dict)
    
    # Reasoning
    utility_score: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    regret_estimate: float = Field(ge=0.0)  # Expected cost if wrong
    trade_offs: dict[str, float] = Field(default_factory=dict)
    
    # Explainability
    reasoning: str
    alternative_actions: list[dict[str, Any]] = Field(default_factory=list)
    
    # Safety
    risk_level: ActionRisk
    requires_human_approval: bool = False
    safety_checks_passed: bool = False
    
    # Execution
    executed: bool = False
    execution_timestamp: Optional[datetime] = None
    execution_result: Optional[dict[str, Any]] = None
    
    # Learning
    outcome_tracked: bool = False
    outcome_kpi_delta: Optional[dict[str, float]] = None


class ActionExecution(BaseModel):
    """Execution record of an action."""
    execution_id: str
    decision_id: str
    action_type: ActionType
    parameters: dict[str, Any]
    
    executed_at: datetime
    executed_by: str = "agent"  # "agent" or "human"
    
    # Pre-execution state (for rollback)
    pre_execution_state: dict[str, Any]
    
    # Post-execution
    execution_success: bool
    execution_message: Optional[str] = None
    
    # Rollback
    rolled_back: bool = False
    rollback_at: Optional[datetime] = None
    rollback_reason: Optional[str] = None


class RegretEstimate(BaseModel):
    """Estimation of regret (cost) for a decision."""
    decision_id: str
    action_type: ActionType
    
    # Regret components
    expected_success_rate_loss: float = 0.0
    expected_latency_increase: float = 0.0
    expected_cost_increase: float = 0.0
    expected_risk_increase: float = 0.0
    
    total_regret: float = 0.0
    
    # Uncertainty
    regret_confidence: float = Field(ge=0.0, le=1.0)
    worst_case_regret: float = 0.0
    
    estimated_at: datetime = Field(default_factory=datetime.utcnow)
