#!/bin/bash

# Simple log checker for KYC system
echo "🔍 KYC System Log Checker"
echo "========================="
echo ""

# Check backend status
BACKEND_PID=$(lsof -ti :8000 2>/dev/null | head -1)
FRONTEND_PID=$(lsof -ti :3001 2>/dev/null | head -1)

if [ ! -z "$BACKEND_PID" ]; then
    echo "✅ Backend: Running (PID: $BACKEND_PID, Port: 8000)"
else
    echo "❌ Backend: Not running"
fi

if [ ! -z "$FRONTEND_PID" ]; then
    echo "✅ Frontend: Running (PID: $FRONTEND_PID, Port: 3001)"
else
    echo "❌ Frontend: Not running"
fi

echo ""
echo "📊 Backend Health:"
curl -s http://localhost:8000/health 2>/dev/null | python3 -m json.tool || echo "  ❌ Backend not responding"

echo ""
echo "🔧 Recent Activity (last 10 lines from /tmp/backend.log):"
echo "-----------------------------------------------------------"
if [ -f /tmp/backend.log ]; then
    tail -10 /tmp/backend.log
else
    echo "  ℹ️  No log file found at /tmp/backend.log"
    echo "  💡 Backend is logging to terminal. Check the terminal where you started uvicorn."
fi

echo ""
echo "📝 To view live logs, run one of these commands:"
echo "  • tail -f /tmp/backend.log           (if file exists)"
echo "  • Check the terminal where uvicorn is running"
echo ""
