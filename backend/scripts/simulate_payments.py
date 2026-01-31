"""Standalone payment simulation script."""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.models.payment import PaymentEvent, PaymentMethod, PaymentOutcome
from backend.agent.orchestrator import PaymentOpsAgent
from backend.storage.memory import MemoryStore
from backend.simulation.payment_stream import PaymentSimulator


async def main():
    """Run payment simulator."""
    print("🚀 Starting PRISM - Payment Reliability & Intelligent Systems Manager...")
    
    # Initialize
    memory_store = MemoryStore()
    agent = PaymentOpsAgent(memory_store)
    simulator = PaymentSimulator(agent)
    
    # Start agent
    await agent.start()
    print("✅ Agent started")
    
    # Start simulator
    print("📊 Starting payment simulation...")
    await simulator.start(events_per_second=2.0)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
