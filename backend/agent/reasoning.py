"""Reasoning Engine: Pattern detection and multi-hypothesis generation."""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import numpy as np
import random
from backend.models.payment import PaymentMetrics, PaymentPattern
from backend.models.state import Hypothesis
from backend.storage.memory import MemoryStore


class PatternDetector:
    """Detects various failure patterns in payment data."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
    
    async def detect_patterns(self, metrics: List[PaymentMetrics]) -> List[PaymentPattern]:
        """Detect all patterns in recent metrics."""
        patterns = []
        
        if not metrics:
            return patterns
        
        # 1. Issuer-specific degradation
        issuer_patterns = await self._detect_issuer_degradation(metrics)
        patterns.extend(issuer_patterns)
        
        # 2. Retry storms
        retry_patterns = await self._detect_retry_storms(metrics)
        patterns.extend(retry_patterns)
        
        # 3. Latency spikes
        latency_patterns = await self._detect_latency_spikes(metrics)
        patterns.extend(latency_patterns)
        
        # 4. Time-window failures
        time_patterns = await self._detect_time_window_failures(metrics)
        patterns.extend(time_patterns)
        
        # 5. Method fatigue
        method_patterns = await self._detect_method_fatigue(metrics)
        patterns.extend(method_patterns)
        
        return patterns
    
    async def _detect_issuer_degradation(self, metrics: List[PaymentMetrics]) -> List[PaymentPattern]:
        """Detect issuer-specific failure rate increases."""
        patterns = []
        
        # Group by issuer
        issuer_metrics: Dict[str, List[PaymentMetrics]] = {}
        for m in metrics:
            if m.issuer_bank:
                issuer_metrics.setdefault(m.issuer_bank, []).append(m)
        
        # Compare each issuer to baseline
        baseline_success_rate = np.mean([m.success_rate for m in metrics])
        
        for issuer, issuer_data in issuer_metrics.items():
            issuer_success_rate = np.mean([m.success_rate for m in issuer_data])
            degradation = baseline_success_rate - issuer_success_rate
            
            if degradation > 0.01:  # 1% degradation threshold (very low for fast demo)
                severity = min(1.0, degradation / 0.20)  # Normalize to 0-1
                
                pattern = PaymentPattern(
                    pattern_type="issuer_degradation",
                    severity=severity,
                    affected_entities={"issuers": [issuer]},
                    time_window=(
                        min(m.window_start for m in issuer_data),
                        max(m.window_end for m in issuer_data)
                    ),
                    evidence={
                        "baseline_success_rate": baseline_success_rate,
                        "issuer_success_rate": issuer_success_rate,
                        "degradation": degradation,
                        "sample_size": len(issuer_data)
                    },
                    detected_at=datetime.utcnow()
                )
                patterns.append(pattern)
        
        return patterns
    
    async def _detect_retry_storms(self, metrics: List[PaymentMetrics]) -> List[PaymentPattern]:
        """Detect excessive retry activity."""
        patterns = []
        
        high_retry_metrics = [m for m in metrics if m.retry_rate > 0.10 or m.avg_retry_count > 0.5]  # Very low threshold
        
        if high_retry_metrics:
            avg_retry_rate = np.mean([m.retry_rate for m in high_retry_metrics])
            avg_retry_count = np.mean([m.avg_retry_count for m in high_retry_metrics])
            
            severity = min(1.0, (avg_retry_rate * 0.5 + avg_retry_count / 5.0))
            
            # Find affected entities
            affected_issuers = list(set(m.issuer_bank for m in high_retry_metrics if m.issuer_bank))
            affected_methods = list(set(str(m.payment_method) for m in high_retry_metrics if m.payment_method))
            
            pattern = PaymentPattern(
                pattern_type="retry_storm",
                severity=severity,
                affected_entities={
                    "issuers": affected_issuers,
                    "methods": affected_methods
                },
                time_window=(
                    min(m.window_start for m in high_retry_metrics),
                    max(m.window_end for m in high_retry_metrics)
                ),
                evidence={
                    "avg_retry_rate": avg_retry_rate,
                    "avg_retry_count": avg_retry_count,
                    "affected_windows": len(high_retry_metrics)
                },
                detected_at=datetime.utcnow()
            )
            patterns.append(pattern)
        
        return patterns
    
    async def _detect_latency_spikes(self, metrics: List[PaymentMetrics]) -> List[PaymentPattern]:
        """Detect latency degradation."""
        patterns = []
        
        # Compute baseline latency
        baseline_latency = np.percentile([m.avg_latency_ms for m in metrics], 50)
        
        high_latency_metrics = [
            m for m in metrics 
            if m.avg_latency_ms > baseline_latency * 1.5  # 50% increase
        ]
        
        if high_latency_metrics:
            avg_latency = np.mean([m.avg_latency_ms for m in high_latency_metrics])
            latency_increase = (avg_latency - baseline_latency) / baseline_latency if baseline_latency > 0 else 0
            
            severity = min(1.0, latency_increase / 2.0)  # Normalize
            
            pattern = PaymentPattern(
                pattern_type="latency_spike",
                severity=severity,
                affected_entities={},
                time_window=(
                    min(m.window_start for m in high_latency_metrics),
                    max(m.window_end for m in high_latency_metrics)
                ),
                evidence={
                    "baseline_latency_ms": baseline_latency,
                    "current_latency_ms": avg_latency,
                    "increase_ratio": latency_increase
                },
                detected_at=datetime.utcnow()
            )
            patterns.append(pattern)
        
        return patterns
    
    async def _detect_time_window_failures(self, metrics: List[PaymentMetrics]) -> List[PaymentPattern]:
        """Detect failures concentrated in specific time windows."""
        patterns = []
        
        # Find windows with failure rate > 10%
        failure_windows = [m for m in metrics if m.success_rate < 0.90]
        
        if len(failure_windows) >= 1:  # At least 1 failure window
            avg_failure_rate = 1.0 - np.mean([m.success_rate for m in failure_windows])
            severity = min(1.0, avg_failure_rate / 0.5)
            
            pattern = PaymentPattern(
                pattern_type="time_window_failures",
                severity=severity,
                affected_entities={},
                time_window=(
                    min(m.window_start for m in failure_windows),
                    max(m.window_end for m in failure_windows)
                ),
                evidence={
                    "avg_failure_rate": avg_failure_rate,
                    "consecutive_failure_windows": len(failure_windows)
                },
                detected_at=datetime.utcnow()
            )
            patterns.append(pattern)
        
        return patterns
    
    async def _detect_method_fatigue(self, metrics: List[PaymentMetrics]) -> List[PaymentPattern]:
        """Detect payment method-specific issues."""
        patterns = []
        
        # Group by method
        method_metrics: Dict[str, List[PaymentMetrics]] = {}
        for m in metrics:
            if m.payment_method:
                method_key = str(m.payment_method)
                method_metrics.setdefault(method_key, []).append(m)
        
        baseline_success = np.mean([m.success_rate for m in metrics])
        
        for method, method_data in method_metrics.items():
            method_success = np.mean([m.success_rate for m in method_data])
            if method_success < baseline_success - 0.1:  # 10% below baseline
                severity = min(1.0, (baseline_success - method_success) / 0.3)
                
                pattern = PaymentPattern(
                    pattern_type="method_fatigue",
                    severity=severity,
                    affected_entities={"methods": [method]},
                    time_window=(
                        min(m.window_start for m in method_data),
                        max(m.window_end for m in method_data)
                    ),
                    evidence={
                        "method": method,
                        "method_success_rate": method_success,
                        "baseline_success_rate": baseline_success
                    },
                    detected_at=datetime.utcnow()
                )
                patterns.append(pattern)
        
        return patterns


class HypothesisGenerator:
    """Generates competing hypotheses for detected patterns."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
    
    async def generate_hypotheses(self, pattern: PaymentPattern) -> List[Hypothesis]:
        """Generate multiple competing hypotheses for a pattern."""
        hypotheses = []
        
        if pattern.pattern_type == "issuer_degradation":
            hypotheses.extend(await self._hypotheses_for_issuer_degradation(pattern))
        elif pattern.pattern_type == "retry_storm":
            hypotheses.extend(await self._hypotheses_for_retry_storm(pattern))
        elif pattern.pattern_type == "latency_spike":
            hypotheses.extend(await self._hypotheses_for_latency_spike(pattern))
        elif pattern.pattern_type == "time_window_failures":
            hypotheses.extend(await self._hypotheses_for_time_window_failures(pattern))
        elif pattern.pattern_type == "method_fatigue":
            hypotheses.extend(await self._hypotheses_for_method_fatigue(pattern))
        
        # Score and rank hypotheses
        for hyp in hypotheses:
            hyp.confidence = await self._compute_hypothesis_confidence(hyp, pattern)
        
        return sorted(hypotheses, key=lambda h: h.confidence, reverse=True)
    
    async def _hypotheses_for_issuer_degradation(self, pattern: PaymentPattern) -> List[Hypothesis]:
        """Generate hypotheses for issuer degradation."""
        issuer = pattern.affected_entities.get("issuers", [""])[0]
        
        hypotheses = [
            Hypothesis(
                hypothesis_id=f"issuer_downtime_{issuer}_{datetime.utcnow().timestamp()}",
                description=f"Issuer {issuer} is experiencing downtime or technical issues",
                confidence=random.uniform(0.45, 0.65),  # More variable initial confidence
                reasoning_chain=[
                    f"Observed {pattern.evidence.get('degradation', 0):.1%} degradation in {issuer}",
                    "Failure rate spike suggests infrastructure problem",
                    "Check issuer status page or recent incidents"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            Hypothesis(
                hypothesis_id=f"network_congestion_{issuer}_{datetime.utcnow().timestamp()}",
                description=f"Network congestion affecting {issuer} payment processing",
                confidence=random.uniform(0.35, 0.55),  # More variable initial confidence
                reasoning_chain=[
                    "Degradation may be due to network issues",
                    "Check latency metrics for correlation"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            Hypothesis(
                hypothesis_id=f"retry_misconfig_{issuer}_{datetime.utcnow().timestamp()}",
                description=f"Retry configuration issue causing failures for {issuer}",
                confidence=random.uniform(0.25, 0.45),  # More variable initial confidence
                reasoning_chain=[
                    "Excessive retries may be causing issuer blocks",
                    "Review retry intervals and limits"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            Hypothesis(
                hypothesis_id=f"risk_false_positive_{issuer}_{datetime.utcnow().timestamp()}",
                description=f"Risk engine false positives blocking {issuer} transactions",
                confidence=random.uniform(0.20, 0.40),  # More variable initial confidence
                reasoning_chain=[
                    "Risk rules may be too aggressive",
                    "Check risk engine logs for correlation"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        ]
        
        return hypotheses
    
    async def _hypotheses_for_retry_storm(self, pattern: PaymentPattern) -> List[Hypothesis]:
        """Generate hypotheses for retry storms."""
        hypotheses = [
            Hypothesis(
                hypothesis_id=f"retry_misconfig_{datetime.utcnow().timestamp()}",
                description="Retry intervals too short, causing retry storms",
                confidence=random.uniform(0.55, 0.75),  # More variable initial confidence
                reasoning_chain=[
                    f"Observed {pattern.evidence.get('avg_retry_rate', 0):.1%} retry rate",
                    "Short retry intervals may not allow transient issues to resolve"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            Hypothesis(
                hypothesis_id=f"persistent_failure_{datetime.utcnow().timestamp()}",
                description="Persistent payment failures requiring multiple retries",
                confidence=random.uniform(0.45, 0.65),  # More variable initial confidence
                reasoning_chain=[
                    "Underlying issue not resolving between retries",
                    "May need to change payment path or method"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        ]
        
        return hypotheses
    
    async def _hypotheses_for_latency_spike(self, pattern: PaymentPattern) -> List[Hypothesis]:
        """Generate hypotheses for latency spikes."""
        hypotheses = [
            Hypothesis(
                hypothesis_id=f"network_congestion_{datetime.utcnow().timestamp()}",
                description="Network congestion causing latency increase",
                confidence=random.uniform(0.45, 0.65),  # More variable initial confidence
                reasoning_chain=[
                    f"Latency increased by {pattern.evidence.get('increase_ratio', 0):.1%}",
                    "Network issues can cause widespread latency"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            ),
            Hypothesis(
                hypothesis_id=f"psp_degradation_{datetime.utcnow().timestamp()}",
                description="PSP infrastructure experiencing slowdown",
                confidence=random.uniform(0.35, 0.55),  # More variable initial confidence
                reasoning_chain=[
                    "PSP may be under load or having issues",
                    "Consider rerouting to alternate PSP"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        ]
        
        return hypotheses
    
    async def _hypotheses_for_time_window_failures(self, pattern: PaymentPattern) -> List[Hypothesis]:
        """Generate hypotheses for time-window failures."""
        hypotheses = [
            Hypothesis(
                hypothesis_id=f"systemic_issue_{datetime.utcnow().timestamp()}",
                description="Systemic issue affecting all payment paths",
                confidence=random.uniform(0.45, 0.65),  # More variable initial confidence
                reasoning_chain=[
                    "Failures across multiple windows suggest systemic problem",
                    "May need to check core infrastructure"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        ]
        
        return hypotheses
    
    async def _hypotheses_for_method_fatigue(self, pattern: PaymentPattern) -> List[Hypothesis]:
        """Generate hypotheses for method fatigue."""
        method = pattern.affected_entities.get("methods", [""])[0]
        
        hypotheses = [
            Hypothesis(
                hypothesis_id=f"method_issue_{method}_{datetime.utcnow().timestamp()}",
                description=f"{method} payment method experiencing issues",
                confidence=random.uniform(0.45, 0.65),  # More variable initial confidence
                reasoning_chain=[
                    f"{method} success rate below baseline",
                    "Method-specific infrastructure may be degraded"
                ],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        ]
        
        return hypotheses
    
    async def _compute_hypothesis_confidence(
        self,
        hypothesis: Hypothesis,
        pattern: PaymentPattern
    ) -> float:
        """Compute confidence score for a hypothesis based on evidence."""
        base_confidence = hypothesis.confidence
        
        # Adjust based on pattern severity
        severity_boost = pattern.severity * 0.2
        
        # Adjust based on supporting evidence
        evidence_boost = len(hypothesis.supporting_evidence) * 0.1
        
        # Penalize counter-evidence
        counter_penalty = len(hypothesis.counter_evidence) * 0.15
        
        confidence = base_confidence + severity_boost + evidence_boost - counter_penalty
        return max(0.0, min(1.0, confidence))


class ReasoningEngine:
    """Main reasoning engine orchestrating pattern detection and hypothesis generation."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
        self.pattern_detector = PatternDetector(memory_store)
        self.hypothesis_generator = HypothesisGenerator(memory_store)
    
    async def reason(self, metrics: List[PaymentMetrics]) -> tuple[List[PaymentPattern], List[Hypothesis]]:
        """Main reasoning entry point."""
        # Detect patterns
        patterns = await self.pattern_detector.detect_patterns(metrics)
        
        # Generate hypotheses for each pattern
        all_hypotheses = []
        for pattern in patterns:
            hypotheses = await self.hypothesis_generator.generate_hypotheses(pattern)
            all_hypotheses.extend(hypotheses)
        
        # Store in memory
        for pattern in patterns:
            await self.memory.store_pattern(pattern)
        
        for hypothesis in all_hypotheses:
            await self.memory.store_hypothesis(hypothesis)
        
        return patterns, all_hypotheses
