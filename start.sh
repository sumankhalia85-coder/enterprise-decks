#!/bin/bash
# Deck Engine Startup Script
set -e

echo "🎯 Deck Engine — Starting Up"
echo "================================"

# Check environment
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  WARNING: OPENAI_API_KEY not set. AI features will fail."
    echo "   Set it with: export OPENAI_API_KEY=sk-..."
fi

# Initialize DB
echo "📦 Initializing database..."
python3 -c "
import sys; sys.path.insert(0, '.')
from database.schema import init_db
from database.synthetic_data import seed_synthetic_data
init_db()
seed_synthetic_data()
print('   ✅ Database ready')
"

echo ""
echo "🚀 Starting backend (FastAPI on port 8000)..."
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"

sleep 2

echo ""
echo "🖥️  Starting frontend (Streamlit on port 8501)..."
streamlit run frontend/app.py \
    --server.port 8501 \
    --server.headless false \
    --browser.gatherUsageStats false &
FRONTEND_PID=$!
echo "   Frontend PID: $FRONTEND_PID"

echo ""
echo "================================"
echo "✅ Deck Engine Running!"
echo "   Backend:  http://localhost:8000"
echo "   Frontend: http://localhost:8501"
echo "   API Docs: http://localhost:8000/docs"
echo "================================"
echo ""
echo "Press Ctrl+C to stop."

# Cleanup on exit
cleanup() {
    echo "Stopping services..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
    exit 0
}
trap cleanup INT TERM

wait
