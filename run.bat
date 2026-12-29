@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    .venv\Scripts\pip.exe install -r requirements.txt
)
echo Starting ShareDL on http://0.0.0.0:8000 ...
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
