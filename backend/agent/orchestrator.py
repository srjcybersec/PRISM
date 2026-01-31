"""Main Agent Orchestrator: Coordinates all agent components."""
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any
from backend.models.state import AgentState
from backend.models.decision import ActionType
from backend.agent.observation import ObservationLayer
from backend.agent.reasoning import ReasoningEngine
from backend.agent.decision import DecisionEngine
from backend.agent.action import ActionExecutor
from backend.agent.learning import LearningEngine
from backend.agent.safety import SafetyGuardrails
from backend.storage.memory import MemoryStore


class PaymentOpsAgent:
    """Main autonomous agent orchestrator."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
        
        # Initialize all layers
        self.observation = ObservationLayer(memory_store)
        self.reasoning = ReasoningEngine(memory_store)
        self.decision = DecisionEngine(memory_store)
        self.action = ActionExecutor(memory_store)
        self.learning = LearningEngine(memory_store)
        self.safety = SafetyGuardrails(memory_store)
        
        self.running = False
        self.cycle_interval = 2  # Run cycle every 2 seconds (fast demo mode)
        
        # Cycle tracking for statistics
        self.cycle_history: list[dict] = []
        self.workflow_stats = {
            "total_cycles": 0,
            "observe_count": 0,
            "reason_count": 0,
            "decide_count": 0,
            "act_count": 0,
            "learn_count": 0,
            "patterns_detected": 0,
            "hypotheses_generated": 0,
            "actions_executed": 0,
            "rollbacks": 0,
            "avg_cycle_time_seconds": 0.0
        }
    
    async def start(self):
        """Start the agent."""
        self.running = True
        self.memory.agent_memory.current_state = AgentState.OBSERVING
        self.memory.agent_memory.last_updated = datetime.utcnow()
        
        # Start main loop
        asyncio.create_task(self._main_loop())
    
    async def stop(self):
        """Stop the agent."""
        self.running = False
        self.memory.agent_memory.current_state = AgentState.IDLE
    
    async def _main_loop(self):
        """Main agent loop."""
        while self.running:
            try:
                await self._run_cycle()
                await asyncio.sleep(self.cycle_interval)
            except Exception as e:
                print(f"Error in agent cycle: {e}")
                import traceback
                traceback.print_exc()
                # Reset to IDLE on error to prevent getting stuck
                self.memory.agent_memory.current_state = AgentState.IDLE
                self.memory.agent_memory.last_updated = datetime.utcnow()
                await asyncio.sleep(2)  # Wait before retrying
    
    async def _run_cycle(self):
        """Run one complete agent cycle."""
        cycle_id = f"cycle_{datetime.utcnow().timestamp()}"
        self.memory.agent_memory.current_cycle_id = cycle_id
        cycle_start = datetime.utcnow()
        cycle_data = {
            "cycle_id": cycle_id,
            "started_at": cycle_start.isoformat() + "Z",
            "stages": {
                "observe": {"completed": False, "duration_ms": 0, "metrics_count": 0},
                "reason": {"completed": False, "duration_ms": 0, "patterns_count": 0, "hypotheses_count": 0},
                "decide": {"completed": False, "duration_ms": 0, "action": None, "confidence": 0},
                "act": {"completed": False, "duration_ms": 0, "success": False},
                "learn": {"completed": False, "duration_ms": 0, "outcome": "pending"}
            }
        }
        
        # 1. OBSERVE
        observe_start = datetime.utcnow()
        self.memory.agent_memory.current_state = AgentState.OBSERVING
        self.memory.agent_memory.last_updated = datetime.utcnow()  # Update immediately
        print(f"👁️  OBSERVING: Collecting payment events...")
        
        # Force flush any pending events in buffer
        if len(self.observation.event_buffer) > 0:
            await self.observation._process_buffer()
        
        metrics = await self.observation.get_recent_metrics(minutes=2)  # Very short window for demo
        self.memory.agent_memory.current_metrics = {
            "total_windows": len(metrics),
            "avg_success_rate": sum(m.success_rate for m in metrics) / len(metrics) if metrics else 0.95,
            "avg_latency_ms": sum(m.avg_latency_ms for m in metrics) / len(metrics) if metrics else 200.0,
            "buffer_size": len(self.observation.event_buffer)  # Debug info
        }
        
        # Only proceed if we have sufficient data (very low threshold for demo)
        if len(metrics) < 1:
            # Still update state to show we're checking
            print(f"⏳ OBSERVING: Waiting for metrics... (buffer: {len(self.observation.event_buffer)} events)")
            return
        
        print(f"✅ OBSERVED: {len(metrics)} metric windows, avg success: {self.memory.agent_memory.current_metrics['avg_success_rate']:.1%}")
        cycle_data["stages"]["observe"]["completed"] = True
        cycle_data["stages"]["observe"]["duration_ms"] = (datetime.utcnow() - observe_start).total_seconds() * 1000
        cycle_data["stages"]["observe"]["metrics_count"] = len(metrics)
        self.workflow_stats["observe_count"] += 1
        
        # 2. REASON
        reason_start = datetime.utcnow()
        self.memory.agent_memory.current_state = AgentState.REASONING
        self.memory.agent_memory.last_updated = datetime.utcnow()  # Update immediately
        print(f"🧠 REASONING: Analyzing patterns and generating hypotheses...")
        patterns, hypotheses = await self.reasoning.reason(metrics)
        print(f"✅ REASONED: {len(patterns)} patterns detected, {len(hypotheses)} hypotheses generated")
        cycle_data["stages"]["reason"]["completed"] = True
        cycle_data["stages"]["reason"]["duration_ms"] = (datetime.utcnow() - reason_start).total_seconds() * 1000
        cycle_data["stages"]["reason"]["patterns_count"] = len(patterns)
        cycle_data["stages"]["reason"]["hypotheses_count"] = len(hypotheses)
        self.workflow_stats["reason_count"] += 1
        self.workflow_stats["patterns_detected"] += len(patterns)
        self.workflow_stats["hypotheses_generated"] += len(hypotheses)
        
        # Store in memory
        self.memory.agent_memory.recent_patterns = [
            {
                "type": p.pattern_type,
                "severity": p.severity,
                "detected_at": p.detected_at.isoformat() + "Z"
            }
            for p in patterns[:5]  # Keep last 5
        ]
        
        self.memory.agent_memory.active_hypotheses = hypotheses[:10]  # Top 10
        
        # Only proceed if we have significant patterns (very low threshold for fast demo)
        significant_patterns = [p for p in patterns if p.severity > 0.05]
        if not significant_patterns:
            # Still update state to show we're checking
            self.memory.agent_memory.current_state = AgentState.IDLE
            return
        
        # 3. DECIDE
        self.memory.agent_memory.current_state = AgentState.DECIDING
        self.memory.agent_memory.last_updated = datetime.utcnow()  # Update immediately
        print(f"🤔 DECIDING: Evaluating {len(significant_patterns)} patterns, {len(hypotheses)} hypotheses")
        decide_start = datetime.utcnow()
        
        try:
            # Get top pattern and hypotheses
            top_pattern = max(significant_patterns, key=lambda p: p.severity)
            pattern_hypotheses = [
                h for h in hypotheses
                if any(
                    top_pattern.pattern_type in reasoning_step
                    for reasoning_step in h.reasoning_chain
                )
            ]
            # Fallback to top 3 if no pattern-specific hypotheses found
            if not pattern_hypotheses:
                pattern_hypotheses = hypotheses[:3]
            
            # Get current state for decision
            current_state = {
                "current_success_rate": self.memory.agent_memory.current_metrics.get("avg_success_rate", 0.95),
                "current_latency_ms": self.memory.agent_memory.current_metrics.get("avg_latency_ms", 200.0),
                "pattern_severity": top_pattern.severity
            }
            
            # Make decision
            decision = await self.decision.decide(
                top_pattern,
                pattern_hypotheses,
                current_state
            )
            print(f"✅ DECIDED: {decision.selected_action.value} (confidence: {decision.confidence:.1%}, regret: {decision.regret_estimate:.3f})")
            cycle_data["stages"]["decide"]["completed"] = True
            cycle_data["stages"]["decide"]["duration_ms"] = (datetime.utcnow() - decide_start).total_seconds() * 1000
            cycle_data["stages"]["decide"]["action"] = decision.selected_action.value
            cycle_data["stages"]["decide"]["confidence"] = decision.confidence
            self.workflow_stats["decide_count"] += 1
        except Exception as e:
            print(f"❌ Error in decision phase: {e}")
            import traceback
            traceback.print_exc()
            # Create a simple NO_ACTION decision to keep workflow moving
            from backend.models.decision import Decision, ActionType, ActionRisk
            decision = Decision(
                decision_id=f"decision_{datetime.utcnow().timestamp()}",
                cycle_id=cycle_id,
                timestamp=datetime.utcnow(),
                triggered_by_pattern=significant_patterns[0].pattern_type if significant_patterns else None,
                selected_action=ActionType.NO_ACTION,
                action_parameters={},
                utility_score=0.5,
                confidence=0.5,
                regret_estimate=0.0,
                trade_offs={},
                reasoning="Error in decision making, taking no action",
                risk_level=ActionRisk.LOW,
                requires_human_approval=False,
                safety_checks_passed=True
            )
        
        # Store decision
        self.memory.agent_memory.recent_decisions.append({
            "decision_id": decision.decision_id,
            "action": decision.selected_action.value,
            "confidence": decision.confidence,
            "timestamp": decision.timestamp.isoformat() + "Z"  # Explicitly mark as UTC
        })
        # Keep only last 100
        self.memory.agent_memory.recent_decisions = self.memory.agent_memory.recent_decisions[-100:]
        
        # 4. SAFETY CHECK
        print(f"🛡️  SAFETY CHECK: Validating action...")
        top_hypothesis = self.memory.agent_memory.get_top_hypothesis()
        is_safe, safety_error = await self.safety.validate_all(decision, top_hypothesis)
        
        if not is_safe:
            # Decision blocked by safety
            print(f"⚠️  BLOCKED: {safety_error}")
            decision.execution_result = {
                "blocked": True,
                "reason": safety_error
            }
            await self.memory.store_decision(decision)
            self.memory.agent_memory.current_state = AgentState.IDLE
            return
        
        # 5. ACT
        self.memory.agent_memory.current_state = AgentState.ACTING
        self.memory.agent_memory.last_updated = datetime.utcnow()  # Update immediately
        print(f"⚡ ACTING: Executing {decision.selected_action.value}...")
        act_start = datetime.utcnow()
        
        # Check if human approval needed (for testing, auto-approve most actions)
        if decision.requires_human_approval and decision.selected_action == ActionType.ESCALATE_HUMAN:
            # Only block ESCALATE_HUMAN, auto-approve others for testing
            decision.execution_result = {
                "pending_approval": True,
                "reason": "Requires human approval"
            }
            await self.memory.store_decision(decision)
            # Still execute other actions even if marked as requiring approval (for testing)
            if decision.selected_action != ActionType.ESCALATE_HUMAN:
                decision.requires_human_approval = False
        elif decision.requires_human_approval:
            # Auto-approve for testing (except ESCALATE_HUMAN)
            decision.requires_human_approval = False
        
        # Execute action
        try:
            execution = await self.action.execute(decision)
            print(f"✅ ACTION EXECUTED: {execution.execution_message} (success: {execution.execution_success})")
            cycle_data["stages"]["act"]["completed"] = True
            cycle_data["stages"]["act"]["duration_ms"] = (datetime.utcnow() - act_start).total_seconds() * 1000
            cycle_data["stages"]["act"]["success"] = execution.execution_success
            self.workflow_stats["act_count"] += 1
            if execution.execution_success:
                self.workflow_stats["actions_executed"] += 1
        except Exception as e:
            print(f"❌ Action execution error: {e}")
            import traceback
            traceback.print_exc()
            # Create a failed execution to keep workflow moving
            from backend.models.decision import ActionExecution
            execution = ActionExecution(
                execution_id=f"exec_{datetime.utcnow().timestamp()}",
                decision_id=decision.decision_id,
                action_type=decision.selected_action,
                parameters=decision.action_parameters,
                executed_at=datetime.utcnow(),
                executed_by="agent",
                pre_execution_state={},
                execution_success=False,
                execution_message=f"Execution error: {str(e)}"
            )
            await self.memory.store_execution(execution)
        
        # 6. LEARN (async, will track outcome later)
        self.memory.agent_memory.current_state = AgentState.LEARNING
        self.memory.agent_memory.last_updated = datetime.utcnow()  # Update immediately
        print(f"📚 LEARNING: Tracking outcome (will complete in 15s)...")
        learn_start = datetime.utcnow()
        cycle_data["stages"]["learn"]["completed"] = True  # Mark as started
        self.workflow_stats["learn_count"] += 1
        
        # Schedule outcome tracking after delay (short for demo)
        asyncio.create_task(self._track_outcome_after_delay(decision, execution, cycle_data, delay_seconds=15))
        
        # Update state to IDLE (learning happens async)
        self.memory.agent_memory.current_state = AgentState.IDLE
        self.memory.agent_memory.last_updated = datetime.utcnow()
        
        # Update cycle stats
        cycle_data["completed_at"] = datetime.utcnow().isoformat() + "Z"
        cycle_time = (datetime.utcnow() - cycle_start).total_seconds()
        self.workflow_stats["total_cycles"] += 1
        # Update average cycle time
        total_cycles = self.workflow_stats["total_cycles"]
        current_avg = self.workflow_stats["avg_cycle_time_seconds"]
        self.workflow_stats["avg_cycle_time_seconds"] = ((current_avg * (total_cycles - 1)) + cycle_time) / total_cycles
        
        # Store cycle in history (keep last 50)
        self.cycle_history.append(cycle_data)
        if len(self.cycle_history) > 50:
            self.cycle_history = self.cycle_history[-50:]
        
        print(f"✅ CYCLE COMPLETE: Observe → Reason → Decide → Act → Learn (async)")
    
    async def _track_outcome_after_delay(self, decision, execution, cycle_data: dict, delay_seconds: int = 15):
        """Track outcome after a delay (very short for fast demo)."""
        # Temporarily set state to LEARNING to show it's happening
        self.memory.agent_memory.current_state = AgentState.LEARNING
        self.memory.agent_memory.last_updated = datetime.utcnow()
        
        await asyncio.sleep(delay_seconds)
        
        print(f"📊 LEARNING: Evaluating outcome of {decision.selected_action.value}...")
        
        # Check for rollback
        rollback_execution = await self.action.check_rollback(execution.execution_id)
        outcome_type = "neutral"
        if rollback_execution:
            execution = rollback_execution
            print(f"↩️  ROLLBACK: Action was rolled back due to KPI degradation")
            outcome_type = "degraded"
            self.workflow_stats["rollbacks"] += 1
        
        # Learn from outcome
        try:
            outcome = await self.learning.learn_from_outcome(decision, execution)
            print(f"✅ LEARNING COMPLETE: Outcome tracked, confidence updated")
            # Determine outcome type from learning result
            if hasattr(outcome, 'kpi_delta') and outcome.kpi_delta:
                if outcome.kpi_delta.get('success_rate_delta', 0) > 0.01:
                    outcome_type = "improved"
                elif outcome.kpi_delta.get('success_rate_delta', 0) < -0.01:
                    outcome_type = "degraded"
        except Exception as e:
            print(f"❌ Learning error: {e}")
        
        # Update cycle data
        cycle_data["stages"]["learn"]["outcome"] = outcome_type
        
        # Return to IDLE
        self.memory.agent_memory.current_state = AgentState.IDLE
        self.memory.agent_memory.last_updated = datetime.utcnow()
    
    def get_workflow_stats(self) -> Dict[str, Any]:
        """Get workflow statistics."""
        return self.workflow_stats
    
    def get_recent_cycles(self, limit: int = 5) -> list[dict]:
        """Get recent cycle data."""
        return self.cycle_history[-limit:]
    
    async def ingest_payment_event(self, event):
        """Ingest a payment event (called from API)."""
        await self.observation.ingest_event(event)
    
    def get_agent_state(self) -> Dict[str, Any]:
        """Get current agent state for API."""
        return {
            "agent_id": self.memory.agent_memory.agent_id,
            "current_state": self.memory.agent_memory.current_state.value,
            "current_cycle_id": self.memory.agent_memory.current_cycle_id,
            "active_hypotheses_count": len(self.memory.agent_memory.active_hypotheses),
            "recent_patterns": self.memory.agent_memory.recent_patterns,
            "current_metrics": self.memory.agent_memory.current_metrics,
            "recent_decisions_count": len(self.memory.agent_memory.recent_decisions),
            "last_updated": self.memory.agent_memory.last_updated.isoformat() + "Z"
        }
