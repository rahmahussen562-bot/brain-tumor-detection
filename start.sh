#!/usr/bin/env bash
# AdaptiveScan unified start script for Render (single web service, two processes).
#
#   * FastAPI evaluator  -> internal port 8000 (not public)
#   * Streamlit UI       -> Render's public $PORT
#
# Streamlit reaches the API through MINDSCAN_API (read by streamlit_app.py).
set -euo pipefail

export MINDSCAN_API="http://localhost:8000"

# 1) Start the FastAPI evaluator in the background on the internal port.
uvicorn api.main:app --host 0.0.0.0 --port 8000 &
API_PID=$!

# If the API dies, take the whole service down so Render restarts it.
trap 'kill $API_PID 2>/dev/null || true' EXIT

# 2) Start Streamlit in the foreground on Render's assigned $PORT.
streamlit run streamlit_app.py \
  --server.port "${PORT:-8501}" \
  --server.address 0.0.0.0 \
  --server.headless true \
  --server.enableCORS false \
  --server.enableXsrfProtection false
