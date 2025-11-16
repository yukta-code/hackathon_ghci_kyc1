#!/bin/bash

# KYC System Log Viewer
echo "🔍 KYC System Logs"
echo "=================="
echo ""

# Find backend process
BACKEND_PID=$(lsof -ti :8000 2>/dev/null | head -1)

if [ -z "$BACKEND_PID" ]; then
    echo "❌ Backend not running on port 8000"
    exit 1
fi

echo "✅ Backend running (PID: $BACKEND_PID)"
echo ""
echo "Choose log view option:"
echo "1) Real-time logs (live tail)"
echo "2) Last 50 lines"
echo "3) Last 100 lines"
echo "4) Search logs (grep)"
echo "5) Error logs only"
echo "6) Verification logs only"
echo ""
read -p "Enter option (1-6): " option

case $option in
    1)
        echo "📡 Showing real-time logs (Press Ctrl+C to stop)..."
        echo ""
        # Use script command to capture terminal output
        script -q /dev/null tail -f /proc/$BACKEND_PID/fd/1 2>/dev/null || \
        tail -f ~/Library/Logs/kyc_backend.log 2>/dev/null || \
        echo "Could not access logs. Try: cd backend && python -m uvicorn main:app --reload --log-level debug"
        ;;
    2)
        echo "📄 Last 50 lines:"
        echo ""
        tail -50 ~/Library/Logs/kyc_backend.log 2>/dev/null || \
        echo "No log file found. Logs are in the backend terminal."
        ;;
    3)
        echo "📄 Last 100 lines:"
        echo ""
        tail -100 ~/Library/Logs/kyc_backend.log 2>/dev/null || \
        echo "No log file found. Logs are in the backend terminal."
        ;;
    4)
        read -p "Search for: " search_term
        echo "🔍 Searching for '$search_term'..."
        echo ""
        grep -i "$search_term" ~/Library/Logs/kyc_backend.log 2>/dev/null || \
        echo "No matches found or log file not accessible."
        ;;
    5)
        echo "❌ Error logs:"
        echo ""
        grep -iE "(error|exception|failed|traceback)" ~/Library/Logs/kyc_backend.log 2>/dev/null | tail -50 || \
        echo "No errors found or log file not accessible."
        ;;
    6)
        echo "✅ Verification logs:"
        echo ""
        grep -iE "(verify|kyc|process_verification|APPROVED|REJECTED|IN_PROGRESS)" ~/Library/Logs/kyc_backend.log 2>/dev/null | tail -50 || \
        echo "No verification logs found."
        ;;
    *)
        echo "Invalid option"
        exit 1
        ;;
esac
