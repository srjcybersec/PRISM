"""FastAPI application for PRISM - Payment Reliability & Intelligent Systems Manager."""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import asyncio
import json
import os
from typing import List
from datetime import datetime

from backend.models.payment import PaymentEvent, PaymentMethod, PaymentOutcome
from backend.models.state import AgentMemory
from backend.agent.orchestrator import PaymentOpsAgent
from backend.storage.memory import MemoryStore
from backend.simulation.payment_stream import PaymentSimulator


# Global agent instance
agent: PaymentOpsAgent = None
memory_store: MemoryStore = None
simulator: PaymentSimulator = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    global agent, memory_store, simulator
    
    # Auto-reset database on every startup (for clean demo/testing)
    # Set RESET_DB=false environment variable to disable auto-reset
    reset_db = os.getenv("RESET_DB", "true").lower() == "true"
    
    if reset_db:
        print("🔄 Auto-resetting database for fresh start...")
    
    # Initialize
    memory_store = MemoryStore(reset_on_startup=reset_db)
    agent = PaymentOpsAgent(memory_store)
    simulator = PaymentSimulator(agent)
    
    # Start agent
    await agent.start()
    
    # Start simulator (optional) - fast for demo
    asyncio.create_task(simulator.start(events_per_second=20.0))
    
    yield
    
    # Cleanup
    await agent.stop()


app = FastAPI(
    title="PRISM - Payment Reliability & Intelligent Systems Manager",
    description="Production-grade autonomous agent for payment operations",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "PRISM - Payment Reliability & Intelligent Systems Manager",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/api/agent/state")
async def get_agent_state():
    """Get current agent state."""
    return agent.get_agent_state()


@app.get("/api/metrics/recent")
async def get_recent_metrics(minutes: int = 30):
    """Get recent payment metrics."""
    metrics = await memory_store.get_recent_metrics(minutes)
    return {
        "metrics": [
            {
                "window_start": m.window_start.isoformat() + "Z",
                "window_end": m.window_end.isoformat() + "Z",
                "total_transactions": m.total_transactions,
                "success_rate": m.success_rate,
                "avg_latency_ms": m.avg_latency_ms,
                "retry_rate": m.retry_rate,
                "data_quality_score": m.data_quality_score
            }
            for m in metrics
        ]
    }


@app.get("/api/patterns/recent")
async def get_recent_patterns():
    """Get recent detected patterns."""
    # Get from agent memory
    return {
        "patterns": agent.memory.agent_memory.recent_patterns
    }


@app.get("/api/hypotheses/active")
async def get_active_hypotheses():
    """Get active hypotheses."""
    hypotheses = agent.memory.agent_memory.active_hypotheses
    return {
        "hypotheses": [
            {
                "hypothesis_id": h.hypothesis_id,
                "description": h.description,
                "confidence": h.confidence,
                "reasoning_chain": h.reasoning_chain,
                "supporting_evidence_count": len(h.supporting_evidence),
                "counter_evidence_count": len(h.counter_evidence)
            }
            for h in hypotheses
        ]
    }


@app.get("/api/decisions/recent")
async def get_recent_decisions(limit: int = 20):
    """Get recent decisions."""
    decisions = agent.memory.agent_memory.recent_decisions[-limit:]
    return {
        "decisions": decisions
    }


@app.post("/api/payments/ingest")
async def ingest_payment(payment: dict):
    """Ingest a payment event."""
    try:
        event = PaymentEvent(
            transaction_id=payment["transaction_id"],
            timestamp=datetime.fromisoformat(payment["timestamp"]),
            merchant_id=payment["merchant_id"],
            payment_method=PaymentMethod(payment["payment_method"]),
            issuer_bank=payment["issuer_bank"],
            acquirer_psp=payment["acquirer_psp"],
            amount=payment["amount"],
            latency_ms=payment["latency_ms"],
            retry_count=payment.get("retry_count", 0),
            outcome=PaymentOutcome(payment["outcome"]),
            error_code=payment.get("error_code"),
            error_message=payment.get("error_message"),
            geo_region=payment.get("geo_region"),
            device_type=payment.get("device_type")
        )
        
        await agent.ingest_payment_event(event)
        
        return {"status": "ingested", "transaction_id": event.transaction_id}
    
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={"error": str(e)}
        )


@app.post("/api/simulation/start")
async def start_simulation():
    """Start payment simulation."""
    if simulator:
        await simulator.start()
        return {"status": "started"}
    return {"status": "error", "message": "Simulator not initialized"}


@app.post("/api/simulation/stop")
async def stop_simulation():
    """Stop payment simulation."""
    if simulator:
        simulator.running = False
        return {"status": "stopped"}
    return {"status": "error", "message": "Simulator not initialized"}


@app.get("/api/workflow/stats")
async def get_workflow_stats():
    """Get workflow statistics."""
    if agent:
        return agent.get_workflow_stats()
    return {"error": "Agent not initialized"}


@app.get("/api/workflow/recent-cycles")
async def get_recent_cycles(limit: int = 5):
    """Get recent workflow cycles."""
    if agent:
        cycles = agent.get_recent_cycles(limit)
        return {"cycles": cycles}
    return {"error": "Agent not initialized", "cycles": []}


@app.post("/api/database/reset")
async def reset_database():
    """Reset/clear all database data (for testing)."""
    if memory_store:
        memory_store.clear_all_data()
        # Reset agent memory
        memory_store.agent_memory = AgentMemory()
        return {"status": "reset", "message": "Database cleared successfully"}
    return {"status": "error", "message": "Memory store not initialized"}


@app.delete("/api/database/reset")
async def delete_database():
    """Delete database file completely (for testing)."""
    if memory_store:
        memory_store.reset_database()
        # Reinitialize
        memory_store._init_database()
        memory_store.agent_memory = AgentMemory()
        return {"status": "deleted", "message": "Database file deleted and recreated"}
    return {"status": "error", "message": "Memory store not initialized"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time updates."""
    await websocket.accept()
    
    try:
        while True:
            # Send agent state updates
            state = agent.get_agent_state()
            await websocket.send_json(state)
            await asyncio.sleep(2)  # Update every 2 seconds
    
    except WebSocketDisconnect:
        pass


if __name__ == "__main__":
    import uvicorn
    import sys
    import os
    
    # Add project root to path for imports
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
