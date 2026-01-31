#!/bin/bash
# Run backend from project root
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
