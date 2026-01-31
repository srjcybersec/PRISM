"""Payment event simulator for testing and development."""
import asyncio
import random
from datetime import datetime, timedelta
from typing import Optional
from backend.models.payment import PaymentEvent, PaymentMethod, PaymentOutcome
from backend.agent.orchestrator import PaymentOpsAgent


class PaymentSimulator:
    """Simulates payment events for testing."""
    
    def __init__(self, agent: PaymentOpsAgent):
        self.agent = agent
        self.running = False
        
        # Simulated issuers and merchants
        self.issuers = ["HDFC", "ICICI", "SBI", "Axis", "Kotak", "PNB"]
        self.merchants = [f"merchant_{i}" for i in range(10)]
        self.psps = ["razorpay", "stripe", "payu", "cashfree"]
        
        # Base success rates (can be degraded)
        self.issuer_success_rates = {issuer: 0.95 for issuer in self.issuers}
        self.method_success_rates = {
            PaymentMethod.CARD: 0.96,
            PaymentMethod.UPI: 0.94,
            PaymentMethod.WALLET: 0.92,
            PaymentMethod.NETBANKING: 0.90
        }
        
        # Simulate degradation scenarios
        self.degradation_active = False
        self.degradation_issuer: Optional[str] = None
        self.degradation_start: Optional[datetime] = None
    
    async def start(self, events_per_second: float = 10.0):
        """Start simulating payment events."""
        self.running = True
        
        # Randomly trigger degradation scenarios
        asyncio.create_task(self._degradation_scenarios())
        
        # Generate events
        while self.running:
            await self._generate_event()
            await asyncio.sleep(1.0 / events_per_second)
    
    async def _generate_event(self):
        """Generate a single payment event."""
        # Random selection
        issuer = random.choice(self.issuers)
        merchant = random.choice(self.merchants)
        method = random.choice(list(PaymentMethod))
        psp = random.choice(self.psps)
        
        # Determine success based on rates
        base_success_rate = self.issuer_success_rates.get(issuer, 0.95)
        method_success_rate = self.method_success_rates.get(method, 0.95)
        combined_success_rate = (base_success_rate + method_success_rate) / 2.0
        
        # Apply degradation if active
        if self.degradation_active and issuer == self.degradation_issuer:
            combined_success_rate *= 0.7  # 30% degradation
        
        # Random outcome
        is_success = random.random() < combined_success_rate
        
        # Generate event
        event = PaymentEvent(
            transaction_id=f"txn_{random.randint(100000, 999999)}",
            timestamp=datetime.utcnow(),
            merchant_id=merchant,
            payment_method=method,
            issuer_bank=issuer,
            acquirer_psp=psp,
            amount=random.uniform(100, 10000),
            latency_ms=random.uniform(150, 400) if is_success else random.uniform(500, 2000),
            retry_count=random.randint(0, 3) if not is_success else 0,
            outcome=PaymentOutcome.SUCCESS if is_success else PaymentOutcome.FAILURE,
            error_code=None if is_success else random.choice(["TIMEOUT", "DECLINED", "NETWORK_ERROR"]),
            error_message=None if is_success else "Payment failed",
            geo_region=random.choice(["IN-MH", "IN-DL", "IN-KA", "IN-TN"]),
            device_type=random.choice(["mobile", "desktop", "tablet"])
        )
        
        # Ingest into agent
        await self.agent.ingest_payment_event(event)
    
    async def _degradation_scenarios(self):
        """Randomly trigger degradation scenarios."""
        while self.running:
            # Wait 5-15 seconds (very fast for demo)
            await asyncio.sleep(random.uniform(5, 15))
            
            if not self.degradation_active:
                # Start degradation
                self.degradation_active = True
                self.degradation_issuer = random.choice(self.issuers)
                self.degradation_start = datetime.utcnow()
                
                # Degrade success rate
                self.issuer_success_rates[self.degradation_issuer] = 0.70
                
                print(f"🔴 Degradation started for {self.degradation_issuer}")
                
                # End degradation after 20-40 seconds (fast for demo)
                await asyncio.sleep(random.uniform(20, 40))
                
                # End degradation
                self.degradation_active = False
                self.issuer_success_rates[self.degradation_issuer] = 0.95
                self.degradation_issuer = None
                self.degradation_start = None
                
                print(f"🟢 Degradation ended for issuer")
