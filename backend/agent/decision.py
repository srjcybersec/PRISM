"""Decision Policy Engine: Trade-off analysis, utility functions, regret estimation."""
from datetime import datetime
from typing import List, Dict, Any, Optional
import numpy as np
import random
from backend.models.decision import Decision, ActionType, ActionRisk, RegretEstimate
from backend.models.state import Hypothesis
from backend.models.payment import PaymentPattern
from backend.storage.memory import MemoryStore


class UtilityFunction:
    """Computes utility scores for different actions."""
    
    def __init__(self):
        # Weights for different objectives
        self.weights = {
            "success_rate": 0.4,
            "latency": 0.2,
            "cost": 0.15,
            "risk": 0.15,
            "user_friction": 0.1
        }
    
    def compute_utility(
        self,
        action_type: ActionType,
        action_params: Dict[str, Any],
        current_state: Dict[str, Any]
    ) -> tuple[float, Dict[str, float]]:
        """
        Compute utility score for an action.
        Returns (utility_score, trade_offs)
        """
        trade_offs = {}
        
        # Estimate impact on each dimension
        success_rate_impact = self._estimate_success_rate_impact(action_type, action_params, current_state)
        latency_impact = self._estimate_latency_impact(action_type, action_params, current_state)
        cost_impact = self._estimate_cost_impact(action_type, action_params, current_state)
        risk_impact = self._estimate_risk_impact(action_type, action_params, current_state)
        friction_impact = self._estimate_friction_impact(action_type, action_params, current_state)
        
        trade_offs = {
            "success_rate_delta": success_rate_impact,
            "latency_delta_ms": latency_impact,
            "cost_delta_percent": cost_impact,
            "risk_delta": risk_impact,
            "friction_delta": friction_impact
        }
        
        # Normalize and compute weighted utility
        # Higher is better, so we want positive impacts
        utility = (
            self.weights["success_rate"] * success_rate_impact +
            self.weights["latency"] * (-latency_impact / 1000.0) +  # Negative because lower latency is better
            self.weights["cost"] * (-cost_impact / 10.0) +  # Negative because lower cost is better
            self.weights["risk"] * (-risk_impact) +  # Negative because lower risk is better
            self.weights["user_friction"] * (-friction_impact)
        )
        
        # Penalize ESCALATE_HUMAN for demo (prefer actionable solutions)
        if action_type == ActionType.ESCALATE_HUMAN:
            utility -= 0.3  # Significant penalty
        
        # Normalize to 0-1 range
        utility_score = max(0.0, min(1.0, (utility + 1.0) / 2.0))
        
        return utility_score, trade_offs
    
    def _estimate_success_rate_impact(
        self,
        action_type: ActionType,
        params: Dict[str, Any],
        state: Dict[str, Any]
    ) -> float:
        """Estimate impact on success rate (positive = improvement)."""
        current_success_rate = state.get("current_success_rate", 0.95)
        
        if action_type == ActionType.ADJUST_RETRY_INTERVAL:
            # Longer intervals may improve success by allowing transient issues to resolve
            interval_multiplier = params.get("interval_multiplier", 1.0)
            return 0.02 * (interval_multiplier - 1.0) if interval_multiplier > 1.0 else -0.01
        
        elif action_type == ActionType.REROUTE_PSP:
            # Rerouting to better PSP should improve success
            return 0.08  # Increased for better utility
        
        elif action_type == ActionType.SUPPRESS_PATH:
            # Suppressing failing paths should improve overall success
            failure_rate = state.get("pattern_severity", 0.0)
            # Base impact + severity-based boost (balanced)
            return 0.02 + (0.05 * failure_rate)  # Minimum 2% improvement, up to 7%
        
        elif action_type == ActionType.DEGRADE_GRACEFULLY:
            # Slower but safer may improve success
            failure_rate = state.get("pattern_severity", 0.0)
            # More impactful when severity is high
            return 0.03 + (0.03 * failure_rate)  # Minimum 3% improvement, up to 6%
        
        return 0.0
    
    def _estimate_latency_impact(
        self,
        action_type: ActionType,
        params: Dict[str, Any],
        state: Dict[str, Any]
    ) -> float:
        """Estimate impact on latency in ms (positive = increase)."""
        if action_type == ActionType.ADJUST_RETRY_INTERVAL:
            interval_multiplier = params.get("interval_multiplier", 1.0)
            return 100.0 * (interval_multiplier - 1.0)  # Longer intervals = higher latency
        
        elif action_type == ActionType.REROUTE_PSP:
            # New PSP may have different latency (reduced penalty for demo)
            return 30.0  # Reduced from 50ms
        
        elif action_type == ActionType.DEGRADE_GRACEFULLY:
            return 150.0  # Reduced latency penalty (was 200ms)
        
        return 0.0
    
    def _estimate_cost_impact(
        self,
        action_type: ActionType,
        params: Dict[str, Any],
        state: Dict[str, Any]
    ) -> float:
        """Estimate cost impact as percentage (positive = increase)."""
        if action_type == ActionType.REROUTE_PSP:
            return 1.5  # Reduced cost penalty (was 2.0)
        
        elif action_type == ActionType.ADJUST_RETRY_INTERVAL:
            # More retries = more cost
            return 0.5
        
        return 0.0
    
    def _estimate_risk_impact(
        self,
        action_type: ActionType,
        params: Dict[str, Any],
        state: Dict[str, Any]
    ) -> float:
        """Estimate risk impact (positive = increase)."""
        if action_type == ActionType.CHANGE_RETRY_LIMIT:
            new_limit = params.get("retry_limit", 3)
            if new_limit > 5:
                return 0.1  # Too many retries = fraud risk
        
        elif action_type == ActionType.SUPPRESS_PATH:
            return -0.05  # Suppressing failing paths reduces risk
        
        return 0.0
    
    def _estimate_friction_impact(
        self,
        action_type: ActionType,
        params: Dict[str, Any],
        state: Dict[str, Any]
    ) -> float:
        """Estimate user friction impact (positive = increase)."""
        if action_type == ActionType.DEGRADE_GRACEFULLY:
            return 0.05  # Reduced friction penalty (was 0.1)
        
        elif action_type == ActionType.SUPPRESS_PATH:
            return 0.02  # Reduced friction penalty (was 0.05)
        
        return 0.0


class RegretEstimator:
    """Estimates regret (cost) of wrong decisions."""
    
    def estimate_regret(
        self,
        action_type: ActionType,
        action_params: Dict[str, Any],
        current_state: Dict[str, Any],
        hypothesis: Optional[Hypothesis] = None
    ) -> RegretEstimate:
        """Estimate regret if this action is wrong."""
        
        # Base regret components
        success_rate_loss = self._estimate_success_rate_loss(action_type, action_params, current_state)
        latency_increase = self._estimate_latency_increase(action_type, action_params)
        cost_increase = self._estimate_cost_increase(action_type, action_params)
        risk_increase = self._estimate_risk_increase(action_type, action_params)
        
        # Uncertainty based on hypothesis confidence
        hypothesis_confidence = hypothesis.confidence if hypothesis else 0.5
        uncertainty_factor = 1.0 - hypothesis_confidence
        
        # Worst case: if hypothesis is completely wrong
        worst_case_success_loss = success_rate_loss * 2.0
        worst_case_latency = latency_increase * 1.5
        worst_case_cost = cost_increase * 1.5
        worst_case_risk = risk_increase * 2.0
        
        # Total regret (weighted)
        total_regret = (
            0.4 * success_rate_loss +
            0.2 * (latency_increase / 1000.0) +
            0.2 * (cost_increase / 10.0) +
            0.2 * risk_increase
        ) * uncertainty_factor
        
        worst_case_regret = (
            0.4 * worst_case_success_loss +
            0.2 * (worst_case_latency / 1000.0) +
            0.2 * (worst_case_cost / 10.0) +
            0.2 * worst_case_risk
        )
        
        return RegretEstimate(
            decision_id="",  # Will be set later
            action_type=action_type,
            expected_success_rate_loss=success_rate_loss * uncertainty_factor,
            expected_latency_increase=latency_increase * uncertainty_factor,
            expected_cost_increase=cost_increase * uncertainty_factor,
            expected_risk_increase=risk_increase * uncertainty_factor,
            total_regret=total_regret,
            regret_confidence=hypothesis_confidence,
            worst_case_regret=worst_case_regret
        )
    
    def _estimate_success_rate_loss(
        self,
        action_type: ActionType,
        params: Dict[str, Any],
        state: Dict[str, Any]
    ) -> float:
        """Estimate success rate loss if action is wrong."""
        if action_type == ActionType.NO_ACTION:
            # No action has high regret if pattern is real (opportunity cost)
            pattern_severity = state.get("pattern_severity", 0.0)
            return 0.03 * pattern_severity  # Higher regret for no action when pattern is severe
        
        elif action_type == ActionType.SUPPRESS_PATH:
            # If we suppress a path that's actually fine, we lose transactions
            return 0.05
        
        elif action_type == ActionType.REROUTE_PSP:
            # If new PSP is worse, we lose success rate
            return 0.03
        
        return 0.01
    
    def _estimate_latency_increase(
        self,
        action_type: ActionType,
        params: Dict[str, Any]
    ) -> float:
        """Estimate latency increase if action is wrong."""
        if action_type == ActionType.ADJUST_RETRY_INTERVAL:
            return 150.0
        
        return 50.0
    
    def _estimate_cost_increase(
        self,
        action_type: ActionType,
        params: Dict[str, Any]
    ) -> float:
        """Estimate cost increase if action is wrong."""
        if action_type == ActionType.REROUTE_PSP:
            return 3.0  # Percentage
        
        return 1.0
    
    def _estimate_risk_increase(
        self,
        action_type: ActionType,
        params: Dict[str, Any]
    ) -> float:
        """Estimate risk increase if action is wrong."""
        if action_type == ActionType.CHANGE_RETRY_LIMIT:
            return 0.1
        
        return 0.05


class DecisionEngine:
    """Main decision engine orchestrating utility and regret analysis."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
        self.utility_function = UtilityFunction()
        self.regret_estimator = RegretEstimator()
    
    async def decide(
        self,
        pattern: PaymentPattern,
        hypotheses: List[Hypothesis],
        current_state: Dict[str, Any]
    ) -> Decision:
        """Make a decision based on pattern and hypotheses."""
        cycle_id = f"cycle_{datetime.utcnow().timestamp()}"
        decision_id = f"decision_{datetime.utcnow().timestamp()}"
        
        # Get top hypothesis
        top_hypothesis = max(hypotheses, key=lambda h: h.confidence) if hypotheses else None
        
        # Generate candidate actions
        candidate_actions = self._generate_candidate_actions(pattern, top_hypothesis, current_state)
        
        # Evaluate each action
        action_scores = []
        for action_type, action_params in candidate_actions:
            utility_score, trade_offs = self.utility_function.compute_utility(
                action_type, action_params, current_state
            )
            
            regret = self.regret_estimator.estimate_regret(
                action_type, action_params, current_state, top_hypothesis
            )
            
            # Net score = utility - regret (weighted)
            # Penalize NO_ACTION when patterns are detected (prefer proactive actions)
            base_net_score = utility_score - (regret.total_regret * 0.3)
            
            if action_type == ActionType.NO_ACTION:
                # Heavy penalty for no_action when there are significant patterns
                pattern_penalty = pattern.severity * 0.5  # Up to 50% penalty
                net_score = base_net_score - pattern_penalty
            else:
                net_score = base_net_score
            
            action_scores.append({
                "action_type": action_type,
                "action_params": action_params,
                "utility_score": utility_score,
                "trade_offs": trade_offs,
                "regret": regret,
                "net_score": net_score
            })
        
        # Select best action (prefer actionable actions for demo)
        # Filter out NO_ACTION and ESCALATE_HUMAN unless they're significantly better
        actionable_actions = [
            a for a in action_scores 
            if a["action_type"] not in [ActionType.ESCALATE_HUMAN, ActionType.NO_ACTION]
        ]
        no_action_scores = [a for a in action_scores if a["action_type"] == ActionType.NO_ACTION]
        escalate_actions = [a for a in action_scores if a["action_type"] == ActionType.ESCALATE_HUMAN]
        
        if actionable_actions:
            # Add diversity penalty: penalize actions used recently to break patterns
            recent_actions = self.memory.agent_memory.recent_decisions[-5:] if hasattr(self.memory.agent_memory, 'recent_decisions') else []
            recent_action_types = [d.get("action") for d in recent_actions]
            
            for action in actionable_actions:
                action_value = action["action_type"].value
                # Progressive penalty: more recent = higher penalty
                if action_value in recent_action_types:
                    # Find how recent this action was used
                    last_used_index = len(recent_action_types) - 1 - recent_action_types[::-1].index(action_value)
                    # Penalty increases for more recent usage (0.15 for last action, 0.10 for 2nd last, 0.05 for 3rd last)
                    if last_used_index == len(recent_action_types) - 1:  # Most recent
                        penalty = 0.15
                    elif last_used_index == len(recent_action_types) - 2:  # 2nd most recent
                        penalty = 0.10
                    else:  # 3rd most recent or older
                        penalty = 0.05
                    action["net_score"] -= penalty
            
            # Add small random variation to break ties and prevent patterns
            for action in actionable_actions:
                action["net_score"] += random.uniform(-0.02, 0.02)  # Small random variation
            
            best_action = max(actionable_actions, key=lambda a: a["net_score"])
            # Only choose NO_ACTION if it's significantly better (0.3 points higher) - very unlikely
            if no_action_scores:
                best_no_action = max(no_action_scores, key=lambda a: a["net_score"])
                if best_no_action["net_score"] > best_action["net_score"] + 0.3:
                    best_action = best_no_action
            # Only choose ESCALATE_HUMAN if it's significantly better (0.2 points higher)
            if escalate_actions:
                best_escalate = max(escalate_actions, key=lambda a: a["net_score"])
                if best_escalate["net_score"] > best_action["net_score"] + 0.2:
                    best_action = best_escalate
        else:
            # Fallback if only NO_ACTION/ESCALATE_HUMAN available
            best_action = max(action_scores, key=lambda a: a["net_score"])
        
        # Determine if human approval needed
        requires_approval = self._requires_human_approval(
            best_action["action_type"],
            best_action["regret"],
            top_hypothesis
        )
        
        # Determine risk level
        risk_level = self._determine_risk_level(
            best_action["action_type"],
            best_action["regret"],
            pattern.severity
        )
        
        # Generate reasoning
        reasoning = self._generate_reasoning(
            pattern,
            top_hypothesis,
            best_action,
            action_scores
        )
        
        # Create decision
        decision = Decision(
            decision_id=decision_id,
            cycle_id=cycle_id,
            timestamp=datetime.utcnow(),
            triggered_by_pattern=pattern.pattern_type,
            primary_hypothesis_id=top_hypothesis.hypothesis_id if top_hypothesis else None,
            all_hypotheses=[h.hypothesis_id for h in hypotheses],
            selected_action=best_action["action_type"],
            action_parameters=best_action["action_params"],
            utility_score=best_action["utility_score"],
            confidence=top_hypothesis.confidence if top_hypothesis else 0.5,
            regret_estimate=best_action["regret"].total_regret,
            trade_offs=best_action["trade_offs"],
            reasoning=reasoning,
            alternative_actions=[
                {
                    "action_type": a["action_type"].value,
                    "utility_score": a["utility_score"],
                    "net_score": a["net_score"]
                }
                for a in action_scores if a != best_action
            ],
            risk_level=risk_level,
            requires_human_approval=requires_approval,
            safety_checks_passed=False  # Will be checked by safety layer
        )
        
        return decision
    
    def _generate_candidate_actions(
        self,
        pattern: PaymentPattern,
        hypothesis: Optional[Hypothesis],
        state: Dict[str, Any]
    ) -> List[tuple[ActionType, Dict[str, Any]]]:
        """Generate candidate actions based on pattern and hypothesis."""
        candidates = []
        
        if pattern.pattern_type == "issuer_degradation":
            candidates.append((ActionType.REROUTE_PSP, {"target_psp": "alternate"}))
            candidates.append((ActionType.ADJUST_RETRY_INTERVAL, {"interval_multiplier": 1.5}))
            candidates.append((ActionType.SUPPRESS_PATH, {"suppress_duration_minutes": 30}))
            candidates.append((ActionType.DEGRADE_GRACEFULLY, {"degrade_factor": 0.8}))  # Add for variety
            # Only escalate if severity is very high
            if pattern.severity > 0.8:
                candidates.append((ActionType.ESCALATE_HUMAN, {}))
        
        elif pattern.pattern_type == "retry_storm":
            candidates.append((ActionType.ADJUST_RETRY_INTERVAL, {"interval_multiplier": 2.0}))
            candidates.append((ActionType.CHANGE_RETRY_LIMIT, {"retry_limit": 2}))
            candidates.append((ActionType.REROUTE_PSP, {"target_psp": "alternate"}))  # Add reroute option
            candidates.append((ActionType.DEGRADE_GRACEFULLY, {"degrade_factor": 0.75}))
        
        elif pattern.pattern_type == "latency_spike":
            candidates.append((ActionType.REROUTE_PSP, {"target_psp": "alternate"}))
            candidates.append((ActionType.DEGRADE_GRACEFULLY, {"degrade_factor": 0.8}))
            candidates.append((ActionType.SUPPRESS_PATH, {"suppress_duration_minutes": 20}))  # Add for variety
        
        elif pattern.pattern_type == "time_window_failures":
            # Prefer actionable solutions over escalation
            candidates.append((ActionType.DEGRADE_GRACEFULLY, {"degrade_factor": 0.7}))
            candidates.append((ActionType.ADJUST_RETRY_INTERVAL, {"interval_multiplier": 1.5}))
            candidates.append((ActionType.REROUTE_PSP, {"target_psp": "alternate"}))  # Add reroute option
            candidates.append((ActionType.SUPPRESS_PATH, {"suppress_duration_minutes": 45}))
            # Only escalate if severity is very high
            if pattern.severity > 0.8:
                candidates.append((ActionType.ESCALATE_HUMAN, {}))
        
        elif pattern.pattern_type == "method_fatigue":
            candidates.append((ActionType.SUPPRESS_PATH, {"suppress_duration_minutes": 60}))
            candidates.append((ActionType.REROUTE_PSP, {"target_psp": "alternate"}))
            candidates.append((ActionType.DEGRADE_GRACEFULLY, {"degrade_factor": 0.85}))  # Add for variety
        
        # Always include no-action as option
        candidates.append((ActionType.NO_ACTION, {}))
        
        return candidates
    
    def _requires_human_approval(
        self,
        action_type: ActionType,
        regret: RegretEstimate,
        hypothesis: Optional[Hypothesis]
    ) -> bool:
        """Determine if action requires human approval."""
        # For testing: Only ESCALATE_HUMAN needs approval, others auto-approve
        if action_type == ActionType.ESCALATE_HUMAN:
            return True
        
        # Very high regret needs approval (raised threshold for testing)
        if regret.total_regret > 0.7:
            return True
        
        # Very low confidence needs approval (lowered threshold for testing)
        if hypothesis and hypothesis.confidence < 0.2:
            return True
        
        return False
    
    def _determine_risk_level(
        self,
        action_type: ActionType,
        regret: RegretEstimate,
        pattern_severity: float
    ) -> ActionRisk:
        """Determine risk level of action."""
        if action_type == ActionType.ESCALATE_HUMAN:
            return ActionRisk.CRITICAL
        
        if regret.total_regret > 0.5 or pattern_severity > 0.8:
            return ActionRisk.HIGH
        
        if regret.total_regret > 0.2 or pattern_severity > 0.5:
            return ActionRisk.MEDIUM
        
        return ActionRisk.LOW
    
    def _generate_reasoning(
        self,
        pattern: PaymentPattern,
        hypothesis: Optional[Hypothesis],
        selected_action: Dict[str, Any],
        all_actions: List[Dict[str, Any]]
    ) -> str:
        """Generate human-readable reasoning for decision."""
        reasoning_parts = []
        
        reasoning_parts.append(f"Detected {pattern.pattern_type} pattern with severity {pattern.severity:.1%}.")
        
        if hypothesis:
            reasoning_parts.append(
                f"Primary hypothesis: {hypothesis.description} "
                f"(confidence: {hypothesis.confidence:.1%})"
            )
        
        reasoning_parts.append(
            f"Selected action: {selected_action['action_type'].value} "
            f"with utility score {selected_action['utility_score']:.2f} "
            f"and estimated regret {selected_action['regret'].total_regret:.3f}."
        )
        
        reasoning_parts.append(
            f"Expected impact: success rate {selected_action['trade_offs'].get('success_rate_delta', 0):+.1%}, "
            f"latency {selected_action['trade_offs'].get('latency_delta_ms', 0):+.0f}ms"
        )
        
        return " ".join(reasoning_parts)
