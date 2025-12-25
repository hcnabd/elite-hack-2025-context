#!/bin/bash
set -e

echo "=================================================="
echo "Starting RIBIF Group 4 - Business & Catalogue"
echo "=================================================="

# S'assurer que PYTHONPATH inclut /app
export PYTHONPATH=/app:${PYTHONPATH}

# Démarrer Streamlit en arrière-plan
echo "Starting Streamlit on port 8502..."
PYTHONPATH=/app streamlit run src/preview/streamlit_app.py \
    --server.port=8502 \
    --server.address=0.0.0.0 \
    --server.headless=true \
    --browser.gatherUsageStats=false &

STREAMLIT_PID=$!
echo "Streamlit started with PID: $STREAMLIT_PID"

# Attendre que Streamlit démarre
sleep 3

# Démarrer l'API FastAPI au premier plan
echo "Starting FastAPI API on port 8003..."
exec python -m src.main
