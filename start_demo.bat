@echo off
REM ===========================================================================
REM AdaptiveScan - one-command LOCAL DEMO launcher (Windows).
REM Starts the FastAPI backend (:8000) in its own window, then the Streamlit UI
REM (:8501) in this window. Close the "AdaptiveScan API" window to stop the backend.
REM ===========================================================================
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (set "PY=.venv\Scripts\python.exe") else (set "PY=python")

echo(
echo   AdaptiveScan live demo
echo   ------------------
echo   Backend : http://localhost:8000   (API docs at /docs)
echo   Frontend: http://localhost:8501   (Streamlit UI)
echo(

echo [1/2] Launching FastAPI backend in a new window...
start "AdaptiveScan API (FastAPI :8000)" cmd /k "%PY% -m uvicorn api.main:app --host 0.0.0.0 --port 8000"

echo [2/2] Waiting for the backend, then launching the Streamlit UI...
timeout /t 3 /nobreak >nul

set "MINDSCAN_API=http://localhost:8000"
"%PY%" -m streamlit run streamlit_app.py --server.port 8501

echo(
echo Streamlit exited. Close the "AdaptiveScan API" window to stop the backend.
endlocal
