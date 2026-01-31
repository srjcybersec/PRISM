"""Memory Store: State and persistence management."""
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import sqlite3
from pathlib import Path
from backend.models.payment import PaymentMetrics, PaymentPattern, PaymentMethod
from backend.models.state import Hypothesis, AgentMemory
from backend.models.decision import Decision, ActionExecution


class MemoryStore:
    """In-memory and persistent storage for agent state."""
    
    def __init__(self, db_path: str = "agent_memory.db", reset_on_startup: bool = False):
        self.db_path = db_path
        self.conn = None
        
        # Reset database if requested (for testing)
        if reset_on_startup:
            self.reset_database()
        
        self._init_database()
        self.agent_memory = AgentMemory()
    
    def _init_database(self):
        """Initialize SQLite database."""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        # Create tables
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                window_start TEXT,
                window_end TEXT,
                issuer_bank TEXT,
                payment_method TEXT,
                merchant_id TEXT,
                total_transactions INTEGER,
                success_count INTEGER,
                failure_count INTEGER,
                success_rate REAL,
                avg_latency_ms REAL,
                p95_latency_ms REAL,
                retry_rate REAL,
                avg_retry_count REAL,
                data_quality_score REAL,
                sample_size_confidence REAL,
                error_code_distribution TEXT,
                created_at TEXT
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_type TEXT,
                severity REAL,
                affected_entities TEXT,
                time_window_start TEXT,
                time_window_end TEXT,
                evidence TEXT,
                detected_at TEXT
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS hypotheses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hypothesis_id TEXT UNIQUE,
                description TEXT,
                confidence REAL,
                supporting_evidence TEXT,
                counter_evidence TEXT,
                reasoning_chain TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                decision_id TEXT UNIQUE,
                cycle_id TEXT,
                timestamp TEXT,
                triggered_by_pattern TEXT,
                primary_hypothesis_id TEXT,
                all_hypotheses TEXT,
                selected_action TEXT,
                action_parameters TEXT,
                utility_score REAL,
                confidence REAL,
                regret_estimate REAL,
                trade_offs TEXT,
                reasoning TEXT,
                alternative_actions TEXT,
                risk_level TEXT,
                requires_human_approval INTEGER,
                safety_checks_passed INTEGER,
                executed INTEGER,
                execution_timestamp TEXT,
                execution_result TEXT,
                outcome_tracked INTEGER,
                outcome_kpi_delta TEXT
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id TEXT UNIQUE,
                decision_id TEXT,
                action_type TEXT,
                parameters TEXT,
                executed_at TEXT,
                executed_by TEXT,
                pre_execution_state TEXT,
                execution_success INTEGER,
                execution_message TEXT,
                rolled_back INTEGER,
                rollback_at TEXT,
                rollback_reason TEXT
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS learning_experiences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                decision_id TEXT,
                pattern_type TEXT,
                action_type TEXT,
                action_params TEXT,
                hypothesis_id TEXT,
                kpi_delta TEXT,
                success INTEGER,
                timestamp TEXT,
                rolled_back INTEGER
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TEXT
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS suppressed_paths (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path_id TEXT,
                suppressed_until TEXT,
                created_at TEXT
            )
        """)
        
        self.conn.commit()
    
    # Metrics storage
    async def store_metrics(self, metrics: PaymentMetrics):
        """Store payment metrics."""
        self.conn.execute("""
            INSERT INTO metrics (
                window_start, window_end, issuer_bank, payment_method, merchant_id,
                total_transactions, success_count, failure_count, success_rate,
                avg_latency_ms, p95_latency_ms, retry_rate, avg_retry_count,
                data_quality_score, sample_size_confidence, error_code_distribution,
                created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            metrics.window_start.isoformat(),
            metrics.window_end.isoformat(),
            metrics.issuer_bank,
            str(metrics.payment_method) if metrics.payment_method else None,
            metrics.merchant_id,
            metrics.total_transactions,
            metrics.success_count,
            metrics.failure_count,
            metrics.success_rate,
            metrics.avg_latency_ms,
            metrics.p95_latency_ms,
            metrics.retry_rate,
            metrics.avg_retry_count,
            metrics.data_quality_score,
            metrics.sample_size_confidence,
            json.dumps(metrics.error_code_distribution),
            datetime.utcnow().isoformat()
        ))
        self.conn.commit()
    
    async def get_metrics_since(self, since: datetime) -> List[PaymentMetrics]:
        """Get metrics since a timestamp."""
        rows = self.conn.execute("""
            SELECT * FROM metrics
            WHERE window_start >= ?
            ORDER BY window_start ASC
        """, (since.isoformat(),)).fetchall()
        
        metrics = []
        for row in rows:
            payment_method = None
            if row["payment_method"]:
                try:
                    payment_method = PaymentMethod(row["payment_method"])
                except (ValueError, KeyError):
                    payment_method = None
            
            metrics.append(PaymentMetrics(
                window_start=datetime.fromisoformat(row["window_start"]),
                window_end=datetime.fromisoformat(row["window_end"]),
                issuer_bank=row["issuer_bank"],
                payment_method=payment_method,
                merchant_id=row["merchant_id"],
                total_transactions=row["total_transactions"],
                success_count=row["success_count"],
                failure_count=row["failure_count"],
                success_rate=row["success_rate"],
                avg_latency_ms=row["avg_latency_ms"],
                p95_latency_ms=row["p95_latency_ms"],
                retry_rate=row["retry_rate"],
                avg_retry_count=row["avg_retry_count"],
                data_quality_score=row["data_quality_score"],
                sample_size_confidence=row["sample_size_confidence"],
                error_code_distribution=json.loads(row["error_code_distribution"] or "{}")
            ))
        return metrics
    
    async def get_recent_metrics(self, minutes: int = 30) -> List[PaymentMetrics]:
        """Get recent metrics."""
        since = datetime.utcnow() - timedelta(minutes=minutes)
        return await self.get_metrics_since(since)
    
    # Pattern storage
    async def store_pattern(self, pattern: PaymentPattern):
        """Store detected pattern."""
        self.conn.execute("""
            INSERT INTO patterns (
                pattern_type, severity, affected_entities, time_window_start,
                time_window_end, evidence, detected_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            pattern.pattern_type,
            pattern.severity,
            json.dumps(pattern.affected_entities),
            pattern.time_window[0].isoformat(),
            pattern.time_window[1].isoformat(),
            json.dumps(pattern.evidence),
            pattern.detected_at.isoformat()
        ))
        self.conn.commit()
    
    # Hypothesis storage
    async def store_hypothesis(self, hypothesis: Hypothesis):
        """Store or update hypothesis."""
        self.conn.execute("""
            INSERT OR REPLACE INTO hypotheses (
                hypothesis_id, description, confidence, supporting_evidence,
                counter_evidence, reasoning_chain, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            hypothesis.hypothesis_id,
            hypothesis.description,
            hypothesis.confidence,
            json.dumps(hypothesis.supporting_evidence),
            json.dumps(hypothesis.counter_evidence),
            json.dumps(hypothesis.reasoning_chain),
            hypothesis.created_at.isoformat(),
            hypothesis.updated_at.isoformat()
        ))
        self.conn.commit()
    
    async def get_hypothesis(self, hypothesis_id: str) -> Optional[Hypothesis]:
        """Get hypothesis by ID."""
        row = self.conn.execute("""
            SELECT * FROM hypotheses WHERE hypothesis_id = ?
        """, (hypothesis_id,)).fetchone()
        
        if not row:
            return None
        
        return Hypothesis(
            hypothesis_id=row["hypothesis_id"],
            description=row["description"],
            confidence=row["confidence"],
            supporting_evidence=json.loads(row["supporting_evidence"] or "[]"),
            counter_evidence=json.loads(row["counter_evidence"] or "[]"),
            reasoning_chain=json.loads(row["reasoning_chain"] or "[]"),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"])
        )
    
    # Decision storage
    async def store_decision(self, decision: Decision):
        """Store decision."""
        self.conn.execute("""
            INSERT OR REPLACE INTO decisions (
                decision_id, cycle_id, timestamp, triggered_by_pattern,
                primary_hypothesis_id, all_hypotheses, selected_action,
                action_parameters, utility_score, confidence, regret_estimate,
                trade_offs, reasoning, alternative_actions, risk_level,
                requires_human_approval, safety_checks_passed, executed,
                execution_timestamp, execution_result, outcome_tracked,
                outcome_kpi_delta
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            decision.decision_id,
            decision.cycle_id,
            decision.timestamp.isoformat(),
            decision.triggered_by_pattern,
            decision.primary_hypothesis_id,
            json.dumps(decision.all_hypotheses),
            decision.selected_action.value,
            json.dumps(decision.action_parameters),
            decision.utility_score,
            decision.confidence,
            decision.regret_estimate,
            json.dumps(decision.trade_offs),
            decision.reasoning,
            json.dumps(decision.alternative_actions),
            decision.risk_level.value,
            1 if decision.requires_human_approval else 0,
            1 if decision.safety_checks_passed else 0,
            1 if decision.executed else 0,
            decision.execution_timestamp.isoformat() if decision.execution_timestamp else None,
            json.dumps(decision.execution_result) if decision.execution_result else None,
            1 if decision.outcome_tracked else 0,
            json.dumps(decision.outcome_kpi_delta) if decision.outcome_kpi_delta else None
        ))
        self.conn.commit()
    
    # Execution storage
    async def store_execution(self, execution: ActionExecution):
        """Store execution."""
        self.conn.execute("""
            INSERT OR REPLACE INTO executions (
                execution_id, decision_id, action_type, parameters,
                executed_at, executed_by, pre_execution_state,
                execution_success, execution_message, rolled_back,
                rollback_at, rollback_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            execution.execution_id,
            execution.decision_id,
            execution.action_type.value,
            json.dumps(execution.parameters),
            execution.executed_at.isoformat(),
            execution.executed_by,
            json.dumps(execution.pre_execution_state),
            1 if execution.execution_success else 0,
            execution.execution_message,
            1 if execution.rolled_back else 0,
            execution.rollback_at.isoformat() if execution.rollback_at else None,
            execution.rollback_reason
        ))
        self.conn.commit()
    
    async def get_recent_actions(self, minutes: int = 60) -> List[Dict[str, Any]]:
        """Get recent actions."""
        rows = self.conn.execute("""
            SELECT * FROM executions
            WHERE executed_at >= ?
            ORDER BY executed_at DESC
        """, ((datetime.utcnow() - timedelta(minutes=minutes)).isoformat(),)).fetchall()
        
        return [dict(row) for row in rows]
    
    # Learning storage
    async def store_learning_experience(self, experience: Dict[str, Any]):
        """Store learning experience."""
        self.conn.execute("""
            INSERT INTO learning_experiences (
                decision_id, pattern_type, action_type, action_params,
                hypothesis_id, kpi_delta, success, timestamp, rolled_back
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            experience.get("decision_id"),
            experience.get("pattern_type"),
            experience.get("action_type"),
            json.dumps(experience.get("action_params", {})),
            experience.get("hypothesis_id"),
            json.dumps(experience.get("kpi_delta", {})),
            1 if experience.get("success", False) else 0,
            experience.get("timestamp"),
            1 if experience.get("rolled_back", False) else 0
        ))
        self.conn.commit()
    
    async def get_learning_experiences(
        self,
        pattern_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get learning experiences."""
        if pattern_type:
            rows = self.conn.execute("""
                SELECT * FROM learning_experiences
                WHERE pattern_type = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (pattern_type, limit)).fetchall()
        else:
            rows = self.conn.execute("""
                SELECT * FROM learning_experiences
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,)).fetchall()
        
        experiences = []
        for row in rows:
            experiences.append({
                "decision_id": row["decision_id"],
                "pattern_type": row["pattern_type"],
                "action_type": row["action_type"],
                "action_params": json.loads(row["action_params"] or "{}"),
                "hypothesis_id": row["hypothesis_id"],
                "kpi_delta": json.loads(row["kpi_delta"] or "{}"),
                "success": bool(row["success"]),
                "timestamp": row["timestamp"],
                "rolled_back": bool(row["rolled_back"])
            })
        return experiences
    
    # Config storage
    async def update_config(self, key: str, value: Any):
        """Update configuration."""
        self.conn.execute("""
            INSERT OR REPLACE INTO config (key, value, updated_at)
            VALUES (?, ?, ?)
        """, (key, json.dumps(value), datetime.utcnow().isoformat()))
        self.conn.commit()
    
    async def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration."""
        row = self.conn.execute("SELECT value FROM config WHERE key = ?", (key,)).fetchone()
        if row:
            return json.loads(row["value"])
        return default
    
    # Suppressed paths
    async def add_suppressed_path(self, path_id: str, duration_minutes: int):
        """Add suppressed path."""
        suppressed_until = datetime.utcnow() + timedelta(minutes=duration_minutes)
        self.conn.execute("""
            INSERT INTO suppressed_paths (path_id, suppressed_until, created_at)
            VALUES (?, ?, ?)
        """, (path_id, suppressed_until.isoformat(), datetime.utcnow().isoformat()))
        self.conn.commit()
    
    # Escalation
    async def create_escalation(self, decision: Decision):
        """Create human escalation."""
        # In production, would create ticket/alert
        # For now, just log
        pass
    
    def reset_database(self):
        """Reset/clear all database data (for testing)."""
        import os
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
            print(f"🗑️  Database reset: {self.db_path} deleted and will be recreated")
    
    def clear_all_data(self):
        """Clear all data from database but keep structure."""
        if self.conn:
            tables = [
                "metrics", "patterns", "hypotheses", "decisions", 
                "executions", "learning_experiences", "config", "suppressed_paths"
            ]
            for table in tables:
                self.conn.execute(f"DELETE FROM {table}")
            self.conn.commit()
            print("🗑️  All data cleared from database")