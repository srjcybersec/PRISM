"""Learning & Feedback Loop: Outcome tracking, confidence updates, memory."""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import numpy as np
from backend.models.decision import Decision, ActionExecution
from backend.models.state import Hypothesis
from backend.models.payment import PaymentMetrics
from backend.storage.memory import MemoryStore


class OutcomeTracker:
    """Tracks outcomes of decisions and updates learning."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
        self.evaluation_window = timedelta(minutes=2)  # Evaluate outcomes after 2 minutes (faster for testing)
    
    async def track_outcome(
        self,
        decision: Decision,
        execution: ActionExecution
    ) -> Dict[str, Any]:
        """Track outcome of a decision and update learning."""
        # Get metrics before and after
        pre_state = execution.pre_execution_state
        post_metrics = await self.memory.get_recent_metrics(minutes=15)
        
        if not post_metrics:
            return {"status": "insufficient_data"}
        
        # Compute KPI deltas
        latest = post_metrics[-1]
        kpi_delta = {
            "success_rate_delta": latest.success_rate - pre_state.get("success_rate", 0.95),
            "latency_delta_ms": latest.avg_latency_ms - pre_state.get("avg_latency_ms", 200.0),
            "failure_rate_delta": (1.0 - latest.success_rate) - pre_state.get("failure_rate", 0.05),
            "transaction_volume_delta": latest.total_transactions - pre_state.get("total_transactions", 0)
        }
        
        # Update decision with outcome
        decision.outcome_tracked = True
        decision.outcome_kpi_delta = kpi_delta
        await self.memory.store_decision(decision)
        
        # Update hypothesis confidence
        if decision.primary_hypothesis_id:
            await self._update_hypothesis_confidence(
                decision.primary_hypothesis_id,
                kpi_delta,
                decision.selected_action
            )
        
        # Store in learning memory
        await self._store_learning_experience(decision, execution, kpi_delta)
        
        return {
            "status": "tracked",
            "kpi_delta": kpi_delta,
            "success": kpi_delta["success_rate_delta"] > 0
        }
    
    async def _update_hypothesis_confidence(
        self,
        hypothesis_id: str,
        kpi_delta: Dict[str, float],
        action_taken: Any
    ):
        """Update hypothesis confidence based on outcome."""
        hypothesis = await self.memory.get_hypothesis(hypothesis_id)
        if not hypothesis:
            return
        
        # If action improved KPIs, increase confidence
        # If action worsened KPIs, decrease confidence
        success_improvement = kpi_delta.get("success_rate_delta", 0.0)
        
        if success_improvement > 0.01:  # 1% improvement
            confidence_boost = min(0.1, success_improvement * 2.0)
            hypothesis.confidence = min(1.0, hypothesis.confidence + confidence_boost)
            hypothesis.add_evidence("outcome", {"success_improvement": success_improvement}, supports=True)
        elif success_improvement < -0.01:  # 1% degradation
            confidence_penalty = min(0.15, abs(success_improvement) * 2.0)
            hypothesis.confidence = max(0.0, hypothesis.confidence - confidence_penalty)
            hypothesis.add_evidence("outcome", {"success_degradation": success_improvement}, supports=False)
        
        hypothesis.updated_at = datetime.utcnow()
        await self.memory.store_hypothesis(hypothesis)
    
    async def _store_learning_experience(
        self,
        decision: Decision,
        execution: ActionExecution,
        kpi_delta: Dict[str, float]
    ):
        """Store learning experience for future reference."""
        experience = {
            "decision_id": decision.decision_id,
            "pattern_type": decision.triggered_by_pattern,
            "action_type": decision.selected_action.value,
            "action_params": decision.action_parameters,
            "hypothesis_id": decision.primary_hypothesis_id,
            "kpi_delta": kpi_delta,
            "success": kpi_delta.get("success_rate_delta", 0.0) > 0,
            "timestamp": datetime.utcnow().isoformat(),
            "rolled_back": execution.rolled_back
        }
        
        await self.memory.store_learning_experience(experience)


class PatternMemory:
    """Long-term memory of patterns and what worked."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
    
    async def recall_similar_pattern(
        self,
        pattern_type: str,
        context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Recall similar past patterns and what actions worked."""
        # Get historical experiences for this pattern type
        experiences = await self.memory.get_learning_experiences(
            pattern_type=pattern_type,
            limit=10
        )
        
        if not experiences:
            return None
        
        # Find experiences with positive outcomes
        successful_experiences = [
            exp for exp in experiences
            if exp.get("success", False) and not exp.get("rolled_back", False)
        ]
        
        if not successful_experiences:
            return None
        
        # Aggregate what worked
        action_counts = {}
        for exp in successful_experiences:
            action_type = exp.get("action_type")
            if action_type:
                action_counts[action_type] = action_counts.get(action_type, 0) + 1
        
        # Most common successful action
        if action_counts:
            best_action = max(action_counts.items(), key=lambda x: x[1])
            return {
                "recommended_action": best_action[0],
                "success_count": best_action[1],
                "total_experiences": len(successful_experiences),
                "avg_success_rate_improvement": np.mean([
                    exp.get("kpi_delta", {}).get("success_rate_delta", 0.0)
                    for exp in successful_experiences
                ])
            }
        
        return None
    
    async def learn_seasonal_pattern(
        self,
        time_of_day: int,
        day_of_week: int,
        metrics: PaymentMetrics
    ):
        """Learn seasonal/time-based patterns."""
        # Store metrics by time pattern
        time_key = f"{day_of_week}_{time_of_day // 6}"  # 4-hour buckets
        
        await self.memory.store_seasonal_pattern(
            time_key=time_key,
            metrics=metrics
        )


class LearningEngine:
    """Main learning engine orchestrating feedback loops."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
        self.outcome_tracker = OutcomeTracker(memory_store)
        self.pattern_memory = PatternMemory(memory_store)
    
    async def learn_from_outcome(
        self,
        decision: Decision,
        execution: ActionExecution
    ) -> Dict[str, Any]:
        """Main learning entry point."""
        # Track outcome
        outcome = await self.outcome_tracker.track_outcome(decision, execution)
        
        # Update pattern memory
        if decision.triggered_by_pattern:
            await self.pattern_memory.recall_similar_pattern(
                decision.triggered_by_pattern,
                {}
            )
        
        return outcome
    
    async def get_action_recommendation(
        self,
        pattern_type: str,
        context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Get action recommendation from memory."""
        return await self.pattern_memory.recall_similar_pattern(pattern_type, context)
