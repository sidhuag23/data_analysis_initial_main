#!/usr/bin/env bash
# =====================================================================
# Run the whole platform LOCALLY without Docker (for quick dev/testing).
# Requires: pip install -r requirements-backend.txt -r requirements-frontend.txt
#
# Usage:  ./scripts/run_local.sh
# Stop:   Ctrl+C  (kills all background services)
# =====================================================================
set -e
cd "$(dirname "$0")/.."

echo "Starting SDG 7.2 platform locally..."

# start each backend microservice in the background
PYTHONPATH=. uvicorn services.etl.main:app          --port 8001 &
PYTHONPATH=. uvicorn services.warehouse.main:app    --port 8002 &
PYTHONPATH=. uvicorn services.analytics.main:app    --port 8003 &
PYTHONPATH=. uvicorn services.ml.main:app           --port 8004 &
PYTHONPATH=. uvicorn services.prescriptive.main:app --port 8005 &
PYTHONPATH=. uvicorn services.gateway.main:app      --port 8000 &

# give services a moment to boot
sleep 4

# trigger the ETL pipeline once so the warehouse is populated
echo "Triggering ETL pipeline..."
curl -s -X POST http://localhost:8000/api/v1/etl/run | head -c 300
echo ""

# start the frontend in the foreground
echo "Starting Streamlit frontend on http://localhost:8501"
cd frontend && PYTHONPATH=. streamlit run app.py --server.port 8501

# when streamlit exits, kill the background services
trap "kill 0" EXIT
