#!/bin/bash
# Run backend with fresh database (Linux/Mac)
echo "Resetting database for fresh start..."
cd "$(dirname "$0")"
rm -f backend/agent_memory.db
echo "Starting backend with fresh database..."
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
