@echo off
REM Run backend with fresh database (Windows)
echo Resetting database for fresh start...
cd /d %~dp0
if exist backend\agent_memory.db del backend\agent_memory.db
echo Starting backend with fresh database...
set PYTHONPATH=%PYTHONPATH%;%CD%
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
