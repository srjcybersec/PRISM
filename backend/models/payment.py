"""Payment event models for ingestion and processing."""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class PaymentMethod(str, Enum):
    CARD = "card"
    UPI = "upi"
    WALLET = "wallet"
    NETBANKING = "netbanking"


class PaymentOutcome(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING = "pending"


class PaymentEvent(BaseModel):
    """Raw payment event from stream."""
    transaction_id: str
    timestamp: datetime
    merchant_id: str
    payment_method: PaymentMethod
    issuer_bank: str
    acquirer_psp: str
    amount: float = Field(gt=0)
    latency_ms: float = Field(ge=0)
    retry_count: int = Field(ge=0, default=0)
    outcome: PaymentOutcome
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    geo_region: Optional[str] = None
    device_type: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "transaction_id": "txn_123456789",
                "timestamp": "2024-01-15T10:30:00Z",
                "merchant_id": "merchant_abc",
                "payment_method": "card",
                "issuer_bank": "HDFC",
                "acquirer_psp": "razorpay",
                "amount": 1500.50,
                "latency_ms": 234.5,
                "retry_count": 0,
                "outcome": "success",
                "error_code": None,
                "geo_region": "IN-MH",
                "device_type": "mobile"
            }
        }


class PaymentMetrics(BaseModel):
    """Aggregated metrics for a time window."""
    window_start: datetime
    window_end: datetime
    issuer_bank: Optional[str] = None
    payment_method: Optional[PaymentMethod] = None
    merchant_id: Optional[str] = None
    
    total_transactions: int = 0
    success_count: int = 0
    failure_count: int = 0
    success_rate: float = 0.0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    retry_rate: float = 0.0
    avg_retry_count: float = 0.0
    
    # Signal confidence
    data_quality_score: float = Field(ge=0.0, le=1.0, default=1.0)
    sample_size_confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    
    # Error breakdown
    error_code_distribution: dict[str, int] = Field(default_factory=dict)


class PaymentPattern(BaseModel):
    """Detected pattern in payment data."""
    pattern_type: str  # "issuer_degradation", "retry_storm", "latency_spike", etc.
    severity: float = Field(ge=0.0, le=1.0)
    affected_entities: dict[str, list[str]]  # e.g., {"issuers": ["HDFC"], "methods": ["card"]}
    time_window: tuple[datetime, datetime]
    evidence: dict[str, float]  # Supporting metrics
    detected_at: datetime
