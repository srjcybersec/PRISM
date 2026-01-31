"""Observation Layer: Data ingestion and signal confidence scoring."""
import asyncio
from datetime import datetime, timedelta
from collections import defaultdict
from typing import List, Optional, Dict, Any
import numpy as np
from backend.models.payment import PaymentEvent, PaymentMetrics, PaymentMethod
from backend.storage.memory import MemoryStore


class SignalConfidenceScorer:
    """Computes confidence scores for payment data signals."""
    
    @staticmethod
    def compute_data_quality_score(events: List[PaymentEvent]) -> float:
        """Assess data quality of a batch of events."""
        if not events:
            return 0.0
        
        # Check for missing critical fields
        missing_fields = 0
        total_fields = 0
        for event in events:
            total_fields += 8  # Critical fields
            if not event.transaction_id:
                missing_fields += 1
            if not event.merchant_id:
                missing_fields += 1
            if not event.issuer_bank:
                missing_fields += 1
            if not event.acquirer_psp:
                missing_fields += 1
            if event.amount <= 0:
                missing_fields += 1
            if event.latency_ms < 0:
                missing_fields += 1
            if event.outcome is None:
                missing_fields += 1
            if event.timestamp is None:
                missing_fields += 1
        
        completeness = 1.0 - (missing_fields / total_fields) if total_fields > 0 else 0.0
        
        # Check for temporal consistency (no future timestamps)
        now = datetime.utcnow()
        future_events = sum(1 for e in events if e.timestamp > now)
        temporal_consistency = 1.0 - (future_events / len(events)) if events else 0.0
        
        # Check for outlier detection (suspicious values)
        amounts = [e.amount for e in events]
        if amounts:
            q1, q3 = np.percentile(amounts, [25, 75])
            iqr = q3 - q1
            outliers = sum(1 for a in amounts if a < q1 - 3*iqr or a > q3 + 3*iqr)
            outlier_ratio = outliers / len(amounts)
            value_consistency = 1.0 - min(outlier_ratio, 0.5)  # Cap at 50% impact
        else:
            value_consistency = 1.0
        
        # Weighted combination
        quality_score = (
            0.4 * completeness +
            0.3 * temporal_consistency +
            0.3 * value_consistency
        )
        
        return max(0.0, min(1.0, quality_score))
    
    @staticmethod
    def compute_sample_size_confidence(count: int, min_samples: int = 10) -> float:
        """Confidence based on sample size."""
        if count < min_samples:
            return count / min_samples
        return min(1.0, 1.0 - np.exp(-count / 100))  # Asymptotic to 1.0


class ObservationLayer:
    """Observes payment events and computes metrics."""
    
    def __init__(self, memory_store: MemoryStore):
        self.memory = memory_store
        self.confidence_scorer = SignalConfidenceScorer()
        self.event_buffer: List[PaymentEvent] = []
        self.window_size = timedelta(seconds=30)  # 30-second windows (fast demo mode)
        self.last_flush_time = datetime.utcnow()
        self.flush_interval = timedelta(seconds=10)  # Force flush every 10 seconds
        
    async def ingest_event(self, event: PaymentEvent):
        """Ingest a single payment event."""
        # Validate event
        if not self._validate_event(event):
            return
        
        # Add to buffer
        self.event_buffer.append(event)
        
        # Process buffer if threshold reached OR time-based flush needed
        now = datetime.utcnow()
        should_flush = (
            len(self.event_buffer) >= 5 or  # Process every 5 events (lower threshold)
            (now - self.last_flush_time) >= self.flush_interval  # Force flush every 10 seconds
        )
        
        if should_flush:
            await self._process_buffer()
            self.last_flush_time = now
    
    def _validate_event(self, event: PaymentEvent) -> bool:
        """Basic validation of payment event."""
        if not event.transaction_id or not event.merchant_id:
            return False
        if event.amount <= 0:
            return False
        if event.timestamp > datetime.utcnow() + timedelta(seconds=10):
            return False  # Reject events too far in future
        return True
    
    async def _process_buffer(self):
        """Process buffered events and compute metrics."""
        if not self.event_buffer:
            return
        
        # Group by time windows
        windowed_events = self._group_by_window(self.event_buffer)
        
        # Compute metrics for each window
        metrics_list = []
        for window_start, events in windowed_events.items():
            metrics = self._compute_metrics(window_start, events)
            if metrics:
                metrics_list.append(metrics)
        
        # Store metrics
        for metrics in metrics_list:
            await self.memory.store_metrics(metrics)
        
        # Clear buffer
        self.event_buffer = []
    
    def _group_by_window(self, events: List[PaymentEvent]) -> Dict[datetime, List[PaymentEvent]]:
        """Group events into time windows."""
        windows = defaultdict(list)
        window_seconds = int(self.window_size.total_seconds())
        
        for event in events:
            # Round down to nearest window boundary
            total_seconds = event.timestamp.minute * 60 + event.timestamp.second
            rounded_seconds = (total_seconds // window_seconds) * window_seconds
            
            window_start = event.timestamp.replace(
                minute=rounded_seconds // 60,
                second=rounded_seconds % 60,
                microsecond=0
            )
            windows[window_start].append(event)
        return dict(windows)
    
    def _compute_metrics(self, window_start: datetime, events: List[PaymentEvent]) -> Optional[PaymentMetrics]:
        """Compute aggregated metrics for a window."""
        if not events:
            return None
        
        window_end = window_start + self.window_size
        
        # Basic counts
        total = len(events)
        success_count = sum(1 for e in events if e.outcome == "success")
        failure_count = total - success_count
        success_rate = success_count / total if total > 0 else 0.0
        
        # Latency metrics
        latencies = [e.latency_ms for e in events]
        avg_latency = np.mean(latencies) if latencies else 0.0
        p95_latency = np.percentile(latencies, 95) if latencies else 0.0
        
        # Retry metrics
        retries = [e.retry_count for e in events]
        retry_rate = sum(1 for r in retries if r > 0) / total if total > 0 else 0.0
        avg_retry_count = np.mean(retries) if retries else 0.0
        
        # Error distribution
        error_dist = defaultdict(int)
        for e in events:
            if e.error_code:
                error_dist[e.error_code] += 1
        
        # Signal confidence
        data_quality = self.confidence_scorer.compute_data_quality_score(events)
        sample_confidence = self.confidence_scorer.compute_sample_size_confidence(total)
        
        # Determine grouping dimensions
        # For now, compute overall metrics (can be extended to group by issuer/method)
        metrics = PaymentMetrics(
            window_start=window_start,
            window_end=window_end,
            total_transactions=total,
            success_count=success_count,
            failure_count=failure_count,
            success_rate=success_rate,
            avg_latency_ms=avg_latency,
            p95_latency_ms=p95_latency,
            retry_rate=retry_rate,
            avg_retry_count=avg_retry_count,
            data_quality_score=data_quality,
            sample_size_confidence=sample_confidence,
            error_code_distribution=dict(error_dist)
        )
        
        return metrics
    
    async def get_recent_metrics(self, minutes: int = 30) -> List[PaymentMetrics]:
        """Get metrics for recent time windows."""
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        return await self.memory.get_metrics_since(cutoff)
    
    async def get_metrics_by_dimension(
        self,
        issuer: Optional[str] = None,
        method: Optional[PaymentMethod] = None,
        merchant: Optional[str] = None,
        minutes: int = 30
    ) -> List[PaymentMetrics]:
        """Get metrics filtered by dimensions."""
        all_metrics = await self.get_recent_metrics(minutes)
        
        filtered = []
        for m in all_metrics:
            if issuer and m.issuer_bank != issuer:
                continue
            if method and m.payment_method != method:
                continue
            if merchant and m.merchant_id != merchant:
                continue
            filtered.append(m)
        
        return filtered
