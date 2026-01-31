@echo off
REM Run backend from project root (Windows)
cd /d %~dp0
set PYTHONPATH=%PYTHONPATH%;%CD%
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
