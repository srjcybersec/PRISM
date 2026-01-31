"""Action Execution Layer: Execute actions with rollback capability."""
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import uuid
from backend.models.decision import Decision, ActionExecution, ActionType
from backend.storage.memory import MemoryStore


class ActionExecutor:
    """Executes actions and manages rollback."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
        self.active_actions: Dict[str, ActionExecution] = {}
        self.rollback_thresholds = {
            "success_rate_drop": 0.02,  # 2% drop triggers rollback
            "latency_increase": 500.0,  # 500ms increase triggers rollback
            "failure_rate_increase": 0.05  # 5% increase triggers rollback
        }
    
    async def execute(self, decision: Decision) -> ActionExecution:
        """Execute a decision's action."""
        execution_id = f"exec_{uuid.uuid4().hex[:12]}"
        
        # Capture pre-execution state
        pre_state = await self._capture_pre_execution_state(decision)
        
        # Execute action
        execution = ActionExecution(
            execution_id=execution_id,
            decision_id=decision.decision_id,
            action_type=decision.selected_action,
            parameters=decision.action_parameters,
            executed_at=datetime.utcnow(),
            executed_by="agent",
            pre_execution_state=pre_state,
            execution_success=False,
            execution_message=None
        )
        
        try:
            if decision.selected_action == ActionType.ADJUST_RETRY_INTERVAL:
                execution.execution_success = await self._adjust_retry_interval(decision.action_parameters)
                execution.execution_message = "Retry interval adjusted"
            
            elif decision.selected_action == ActionType.CHANGE_RETRY_LIMIT:
                execution.execution_success = await self._change_retry_limit(decision.action_parameters)
                execution.execution_message = "Retry limit changed"
            
            elif decision.selected_action == ActionType.REROUTE_PSP:
                execution.execution_success = await self._reroute_psp(decision.action_parameters)
                execution.execution_message = "PSP rerouted"
            
            elif decision.selected_action == ActionType.SUPPRESS_PATH:
                execution.execution_success = await self._suppress_path(decision.action_parameters)
                execution.execution_message = "Path suppressed"
            
            elif decision.selected_action == ActionType.DEGRADE_GRACEFULLY:
                execution.execution_success = await self._degrade_gracefully(decision.action_parameters)
                execution.execution_message = "Graceful degradation enabled"
            
            elif decision.selected_action == ActionType.ESCALATE_HUMAN:
                execution.execution_success = await self._escalate_human(decision)
                execution.execution_message = "Escalated to human operator"
            
            elif decision.selected_action == ActionType.NO_ACTION:
                execution.execution_success = True
                execution.execution_message = "No action taken"
            
            else:
                execution.execution_message = f"Unknown action type: {decision.selected_action}"
        
        except Exception as e:
            execution.execution_success = False
            execution.execution_message = f"Execution error: {str(e)}"
        
        # Store execution
        await self.memory.store_execution(execution)
        self.active_actions[execution_id] = execution
        
        # Mark decision as executed
        decision.executed = True
        decision.execution_timestamp = execution.executed_at
        decision.execution_result = {
            "execution_id": execution_id,
            "success": execution.execution_success,
            "message": execution.execution_message
        }
        await self.memory.store_decision(decision)
        
        return execution
    
    async def _capture_pre_execution_state(self, decision: Decision) -> Dict[str, Any]:
        """Capture system state before execution for rollback."""
        # Get current metrics
        recent_metrics = await self.memory.get_recent_metrics(minutes=5)
        
        if recent_metrics:
            latest = recent_metrics[-1]
            return {
                "success_rate": latest.success_rate,
                "avg_latency_ms": latest.avg_latency_ms,
                "failure_rate": 1.0 - latest.success_rate,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        return {
            "success_rate": 0.95,  # Default
            "avg_latency_ms": 200.0,
            "failure_rate": 0.05,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _adjust_retry_interval(self, params: Dict[str, Any]) -> bool:
        """Adjust retry interval multiplier."""
        multiplier = params.get("interval_multiplier", 1.5)
        # In production, this would update actual retry configuration
        await self.memory.update_config("retry_interval_multiplier", multiplier)
        return True
    
    async def _change_retry_limit(self, params: Dict[str, Any]) -> bool:
        """Change retry limit."""
        limit = params.get("retry_limit", 3)
        await self.memory.update_config("max_retry_limit", limit)
        return True
    
    async def _reroute_psp(self, params: Dict[str, Any]) -> bool:
        """Reroute to alternate PSP."""
        target_psp = params.get("target_psp", "alternate")
        # In production, this would update routing rules
        await self.memory.update_config("primary_psp", target_psp)
        return True
    
    async def _suppress_path(self, params: Dict[str, Any]) -> bool:
        """Suppress a failing payment path."""
        duration = params.get("suppress_duration_minutes", 30)
        # In production, this would add path to suppression list
        await self.memory.add_suppressed_path(
            path_id="suppressed_path",
            duration_minutes=duration
        )
        return True
    
    async def _degrade_gracefully(self, params: Dict[str, Any]) -> bool:
        """Enable graceful degradation mode."""
        factor = params.get("degrade_factor", 0.8)
        await self.memory.update_config("degradation_factor", factor)
        return True
    
    async def _escalate_human(self, decision: Decision) -> bool:
        """Escalate to human operator."""
        # In production, this would create a ticket/alert
        await self.memory.create_escalation(decision)
        return True
    
    async def check_rollback(self, execution_id: str) -> Optional[ActionExecution]:
        """Check if an action should be rolled back based on KPIs."""
        if execution_id not in self.active_actions:
            return None
        
        execution = self.active_actions[execution_id]
        
        # Only check rollback for actions that can be rolled back
        if execution.rolled_back or execution.action_type == ActionType.NO_ACTION:
            return None
        
        # Get post-execution metrics
        post_metrics = await self.memory.get_recent_metrics(minutes=5)
        if not post_metrics:
            return None
        
        latest = post_metrics[-1]
        pre_state = execution.pre_execution_state
        
        # Check rollback conditions
        success_rate_drop = pre_state.get("success_rate", 0.95) - latest.success_rate
        latency_increase = latest.avg_latency_ms - pre_state.get("avg_latency_ms", 200.0)
        failure_rate_increase = (1.0 - latest.success_rate) - pre_state.get("failure_rate", 0.05)
        
        should_rollback = (
            success_rate_drop > self.rollback_thresholds["success_rate_drop"] or
            latency_increase > self.rollback_thresholds["latency_increase"] or
            failure_rate_increase > self.rollback_thresholds["failure_rate_increase"]
        )
        
        if should_rollback:
            # Perform rollback
            await self._rollback_action(execution)
            return execution
        
        return None
    
    async def _rollback_action(self, execution: ActionExecution):
        """Rollback an action by restoring pre-execution state."""
        execution.rolled_back = True
        execution.rollback_at = datetime.utcnow()
        execution.rollback_reason = "KPI degradation detected"
        
        # Restore configuration
        pre_state = execution.pre_execution_state
        
        # In production, this would restore actual configuration
        # For now, we just mark it as rolled back
        await self.memory.store_execution(execution)
        
        # Remove from active actions
        if execution.execution_id in self.active_actions:
            del self.active_actions[execution.execution_id]
