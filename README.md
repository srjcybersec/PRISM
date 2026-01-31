# PRISM
## Payment Reliability & Intelligent Systems Manager

A production-grade autonomous agent system for real-time payment operations management in fintech environments processing millions of transactions.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND DASHBOARD (React/Next.js)            │
│  - Workflow Loop Visualization (Observe → Reason → Decide →    │
│    Act → Learn)                                                 │
│  - Live Payment Health Map                                       │
│  - Agent Thought Timeline                                        │
│  - Confidence Meters & Risk Indicators                          │
│  - Action History & Metrics Overview                            │
└─────────────────────────────────────────────────────────────────┘
                              ↕ WebSocket/HTTP
┌─────────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND                               │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  OBSERVATION LAYER                                        │  │
│  │  - Payment Stream Ingestion                               │  │
│  │  - Signal Confidence Scoring                              │  │
│  │  - Data Quality Detection                                 │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  REASONING ENGINE                                        │  │
│  │  - Pattern Detection (issuer, time, retry, latency)      │  │
│  │  - Multi-Hypothesis Generation                           │  │
│  │  - Evidence Scoring & Confidence                         │  │
│  │  - Explainability Layer                                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  DECISION POLICY ENGINE                                  │  │
│  │  - Utility Functions                                      │  │
│  │  - Trade-off Analysis                                    │  │
│  │  - Regret Estimation                                     │  │
│  │  - Uncertainty-Aware Decisions                           │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  SAFETY & GUARDRAILS                                     │  │
│  │  - Action Validation                                     │  │
│  │  - Human Escalation Rules                                │  │
│  │  - Hard Limits Enforcement                               │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  ACTION EXECUTION LAYER                                  │  │
│  │  - Retry Interval Adjustment                             │  │
│  │  - PSP Rerouting                                         │  │
│  │  - Path Suppression                                      │  │
│  │  - Rollback Logic                                        │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  LEARNING & FEEDBACK LOOP                                │  │
│  │  - Outcome Tracking                                      │  │
│  │  - Hypothesis Confidence Updates                         │  │
│  │  - Long-term Memory                                      │  │
│  │  - Seasonal Pattern Learning                            │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              ↓                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  ORCHESTRATOR                                             │  │
│  │  - Coordinates all layers                                 │  │
│  │  - Manages agent lifecycle                               │  │
│  │  - Tracks workflow statistics                            │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  STATE & MEMORY (SQLite/PostgreSQL)                      │  │
│  │  - Agent State                                           │  │
│  │  - Decision History                                      │  │
│  │  - Pattern Memory                                        │  │
│  │  - KPI Tracking                                          │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌─────────────────────────────────────────────────────────────────┐
│                    PAYMENT DATA STREAM                           │
│  - Simulated Payment Events (for development)                   │
│  - Kafka/Redpanda Integration (for production)                  │
└─────────────────────────────────────────────────────────────────┘
```

## Agent Lifecycle

1. **OBSERVE**: Continuously ingest payment events, compute signal confidence
2. **REASON**: Detect patterns, generate competing hypotheses with evidence
3. **DECIDE**: Evaluate trade-offs, estimate regret, select optimal action
4. **ACT**: Execute action with safety checks, log for audit
5. **LEARN**: Track outcomes, update confidence, store in memory
6. **LOOP**: Continuous cycle with state persistence

## Core Principles

- **No Hard-Coded Rules**: Decisions based on utility functions and learned patterns
- **Multi-Hypothesis Reasoning**: Always consider multiple explanations
- **Explainability**: Every decision has human-readable rationale
- **Safety First**: Guardrails, rollback, human escalation
- **Learning**: Continuous improvement from outcomes

## Safety Mechanisms

- **Action Boundaries**: Defined limits on autonomous actions
- **Human Escalation**: Low confidence or high-risk decisions require approval
- **Rollback Logic**: Automatic reversion if KPIs worsen
- **Bias Prevention**: Fair routing, merchant protection
- **Audit Trail**: Complete logging of all decisions and actions

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- SQLite (included with Python, used by default)
- PostgreSQL (optional, for production - can replace SQLite)

### Installation

```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

### Running

**Option 1: Using scripts (recommended)**

```bash
# Start backend (from project root)
# Windows:
run_backend.bat

# Linux/Mac:
chmod +x run_backend.sh
./run_backend.sh

# Start frontend
cd frontend
npm run dev
```

**Option 2: Manual**

```bash
# Start backend (from project root)
export PYTHONPATH="${PYTHONPATH}:$(pwd)"  # Linux/Mac
# or
set PYTHONPATH=%PYTHONPATH%;%CD%  # Windows
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Start frontend
cd frontend
npm run dev

# Start payment simulator (optional, in separate terminal)
python backend/scripts/simulate_payments.py
```

The backend will start on http://localhost:8000
The frontend will start on http://localhost:3000

**Note**: 
- The payment simulator is automatically started with the backend (20 events/second for fast demo)
- Database is automatically reset on startup (set `RESET_DB=false` environment variable to disable)
- Agent runs cycles every 2 seconds for fast demonstration
- Use `run_backend_fresh.bat` or `run_backend_fresh.sh` for guaranteed fresh start

## Project Structure

```
.
├── backend/
│   ├── agent/
│   │   ├── observation.py      # Data ingestion & signal confidence
│   │   ├── reasoning.py        # Pattern detection & hypothesis generation
│   │   ├── decision.py         # Policy engine & trade-offs
│   │   ├── action.py           # Action execution & rollback
│   │   ├── learning.py         # Feedback loop & memory
│   │   ├── safety.py           # Guardrails & boundaries
│   │   └── orchestrator.py     # Main agent orchestrator
│   ├── models/
│   │   ├── payment.py          # Payment event models
│   │   ├── state.py            # Agent state models
│   │   └── decision.py         # Decision & action models
│   ├── storage/
│   │   └── memory.py           # State & memory management (SQLite)
│   ├── simulation/
│   │   └── payment_stream.py   # Payment event simulator
│   ├── scripts/
│   │   └── simulate_payments.py # Standalone simulator script
│   └── main.py                  # FastAPI application
├── frontend/
│   ├── components/
│   │   ├── Dashboard.tsx         # Main dashboard
│   │   ├── WorkflowLoop.tsx     # Workflow visualization
│   │   ├── HealthMap.tsx        # Payment health map
│   │   ├── ThoughtTimeline.tsx # Reasoning timeline
│   │   ├── ActionPanel.tsx     # Action history
│   │   ├── MetricsOverview.tsx # Metrics display
│   │   ├── ConfidenceMeters.tsx # Confidence visualization
│   │   └── AgentStateContext.tsx # State management
│   ├── pages/
│   │   ├── index.tsx           # Main page
│   │   └── _app.tsx            # App wrapper
│   └── public/
│       └── prism-logo.svg      # PRISM logo
├── run_backend.bat             # Windows backend script
├── run_backend.sh              # Linux/Mac backend script
├── run_backend_fresh.bat       # Windows fresh start script
├── run_backend_fresh.sh        # Linux/Mac fresh start script
└── README.md
```

## Key Features

- **Real-time Pattern Detection**: Identifies issuer degradation, retry storms, latency issues
- **Multi-Hypothesis Reasoning**: Generates competing explanations with confidence scores
- **Utility-Based Decisions**: Explicit trade-off modeling, not rule-based
- **Regret Estimation**: Predicts cost of wrong decisions before acting
- **Automatic Rollback**: Reverts actions that worsen KPIs
- **Long-term Memory**: Learns from historical patterns and seasonal trends
- **Production UI**: Fintech-grade dashboard with real-time insights
- **Workflow Visualization**: Real-time display of complete agent lifecycle (Observe → Reason → Decide → Act → Learn)
- **Fast Demo Mode**: Optimized for demonstrations (2-second cycles, 30-second windows, 15-second learning)

## Agent Lifecycle Details

### Observation Phase
- Ingests payment events in real-time
- Computes signal confidence scores (data quality, sample size)
- Aggregates metrics into time windows (default: 30 seconds for fast demo)
- Detects noisy or misleading data before reasoning
- Processes events in batches for efficiency

### Reasoning Phase
- **Pattern Detection**: Identifies 5 types of patterns:
  - Issuer-specific degradation
  - Retry storms
  - Latency spikes
  - Time-window failures
  - Payment method fatigue

- **Hypothesis Generation**: For each pattern, generates 2-4 competing hypotheses:
  - Each hypothesis has confidence score (0-1)
  - Supporting and counter-evidence tracked
  - Human-readable reasoning chain

### Decision Phase
- **Utility Function**: Computes multi-objective utility:
  - Success rate (40% weight)
  - Latency (20% weight)
  - Cost (15% weight)
  - Risk (15% weight)
  - User friction (10% weight)

- **Regret Estimation**: Before acting, estimates:
  - Expected cost if decision is wrong
  - Worst-case scenario impact
  - Uncertainty factor based on hypothesis confidence

- **Trade-off Analysis**: Explicitly models:
  - Success rate vs latency
  - Cost vs risk
  - User experience vs system stability

### Action Phase
- **Safety Checks**: Validates action against:
  - Hard limits (max retries, max reroutes)
  - Human approval requirements
  - Bias prevention rules
  - Merchant protection policies

- **Execution**: Actions include:
  - Adjust retry intervals
  - Change retry limits
  - Reroute to alternate PSP
  - Suppress failing paths
  - Enable graceful degradation
  - Escalate to humans

- **Rollback**: Automatic if:
  - Success rate drops >2%
  - Latency increases >500ms
  - Failure rate increases >5%

### Learning Phase
- **Outcome Tracking**: Monitors KPIs 15 seconds after action (async, non-blocking)
- **Confidence Updates**: Adjusts hypothesis confidence based on results
- **Pattern Memory**: Stores what worked in similar past scenarios
- **Seasonal Learning**: Tracks time-based patterns (hour of day, day of week)
- **Automatic Rollback**: Reverts actions if KPIs degrade significantly

## Safety Mechanisms

### Hard Limits
- Maximum retry limit: 5
- Maximum retry interval multiplier: 3.0x
- Maximum suppressed paths: 3
- Maximum PSP reroutes per hour: 10
- Maximum action regret: 0.5

### Human Escalation Triggers
- Hypothesis confidence < 40%
- Regret estimate > 30%
- Critical risk actions (suppress path, escalate)
- High severity patterns (>80%)

### Bias Prevention
- Fair routing distribution checks
- Merchant discrimination detection
- Silent failure prevention
- Transparent action logging

## API Endpoints

- `GET /api/agent/state` - Get current agent state
- `GET /api/metrics/recent?minutes=30` - Get recent payment metrics
- `GET /api/patterns/recent` - Get detected patterns
- `GET /api/hypotheses/active` - Get active hypotheses
- `GET /api/decisions/recent?limit=20` - Get recent decisions
- `GET /api/workflow/stats` - Get workflow statistics (cycles, patterns, actions)
- `GET /api/workflow/recent-cycles?limit=5` - Get recent workflow cycles
- `POST /api/payments/ingest` - Ingest a payment event
- `POST /api/database/reset` - Reset database (for testing)
- `POST /api/database/delete` - Delete database (for testing)
- `WS /ws` - WebSocket for real-time updates

## Frontend Features

- **Workflow Loop Visualization**: Real-time visualization of the complete agent lifecycle (Observe → Reason → Decide → Act → Learn)
- **Workflow Statistics**: Total cycles, patterns detected, hypotheses generated, actions executed, average cycle time
- **Live Payment Health Map**: Visual representation of payment health by issuer/method
- **Agent Thought Timeline**: Shows reasoning process (hypotheses → decisions)
- **Confidence Meters**: Real-time hypothesis confidence visualization
- **Action History**: Complete audit trail of agent actions
- **Metrics Overview**: Success rate, latency, retry rate, data quality
- **Real-time Updates**: HTTP polling-based live updates every 1 second

## Development Status

This is a production-grade implementation with:
- ✅ Full agent architecture (7 layers: Observation, Reasoning, Decision, Safety, Action, Learning, Orchestrator)
- ✅ Multi-hypothesis reasoning (2-4 hypotheses per pattern)
- ✅ Safety guardrails (hard limits, human escalation, automatic rollback)
- ✅ Learning feedback loop (outcome tracking, confidence updates, pattern memory)
- ✅ Production UI (React/Next.js with Tailwind CSS, modern fintech aesthetic)
- ✅ Workflow visualization (real-time agent lifecycle display)
- ✅ Payment simulation (configurable degradation scenarios, 20 events/second)
- ✅ Automatic database reset (for clean demo/testing)
- ✅ Fast demo mode (2-second cycles, 30-second metric windows, 15-second learning delay)
- ✅ Comprehensive documentation
- ✅ SQLite persistence (PostgreSQL-ready for production)
- ✅ RESTful API with workflow statistics endpoints
- ✅ Real-time updates (HTTP polling every 1 second)

## Fast Demo Mode

The system is configured for fast demonstrations:

- **Cycle Interval**: 2 seconds (vs 5 seconds in production)
- **Metric Windows**: 30 seconds (vs 5 minutes in production)
- **Learning Delay**: 15 seconds (vs 15 minutes in production)
- **Event Rate**: 20 events/second (vs 10 events/second in production)
- **Auto-Reset**: Database resets on every startup (set `RESET_DB=false` to disable)

These settings allow you to see the complete agent loop (Observe → Reason → Decide → Act → Learn) within 2-3 minutes.

## Production Considerations

For production deployment:

1. **Database**: Replace SQLite with PostgreSQL or Redis
2. **Streaming**: Integrate Kafka/Redpanda for payment events
3. **Monitoring**: Add Prometheus metrics, Grafana dashboards
4. **Alerting**: Integrate with PagerDuty/Slack for escalations
5. **Scaling**: Use horizontal scaling with load balancer
6. **Security**: Add authentication, rate limiting, API keys
7. **Logging**: Integrate with ELK stack or similar
8. **Testing**: Add unit tests, integration tests, load tests
9. **Timing**: Adjust cycle intervals, window sizes, and learning delays for production workloads

## License

MIT License - See LICENSE file for details

## Contributing

This is a production-grade reference implementation. Contributions welcome!
