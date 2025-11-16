# 📋 How to Check KYC System Logs

## Quick Log Commands

### View Recent Logs (Last 50 lines)
```bash
cd backend
tail -50 /tmp/backend.log
```

### Watch Logs in Real-Time
```bash
cd backend
tail -f /tmp/backend.log
```
Press `Ctrl+C` to stop watching.

### Search for Errors
```bash
cd backend
grep -iE "error|exception|traceback" /tmp/backend.log | tail -20
```

### Check Verification Results
```bash
cd backend
grep -iE "APPROVED|REJECTED|IN_PROGRESS|verify" /tmp/backend.log | tail -20
```

### Check DEMO Mode Status
```bash
cd backend
grep -i "DEMO" /tmp/backend.log | tail -10
```

## Check System Status

### Is Backend Running?
```bash
lsof -i :8000
```

### Is Frontend Running?
```bash
lsof -i :3001
```

### Check Database Connection
```bash
psql kyc_db -c "SELECT COUNT(*) FROM kyc_records;"
```

## Troubleshooting

### Backend Not Starting?
1. Check if port 8000 is in use:
   ```bash
   lsof -i :8000
   ```
2. Kill old processes:
   ```bash
   kill -9 $(lsof -ti :8000)
   ```
3. Restart backend:
   ```bash
   cd backend
   export DATABASE_URL="postgresql://ymisra@localhost:5432/kyc_db"
   venv/bin/python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

### Verification Failing?
Check if services are in DEMO mode:
```bash
cd backend
grep "Running in DEMO mode" /tmp/backend.log
```

You should see:
- ✅ OCR Service: Running in DEMO mode
- ✅ Face Verification: Running in DEMO mode
- ✅ Forgery Detection: Running in DEMO mode
- ✅ Storage: Running in DEMO mode

### AWS Errors?
All AWS errors are expected when running in DEMO mode. The system automatically falls back to simulated responses.

## Real-Time Monitoring

### Open 3 terminals and run:

**Terminal 1 - Backend Logs:**
```bash
cd backend && tail -f /tmp/backend.log
```

**Terminal 2 - Database Queries:**
```bash
watch -n 2 'psql kyc_db -c "SELECT id, status, risk_score, created_at FROM kyc_records ORDER BY created_at DESC LIMIT 5;"'
```

**Terminal 3 - System Status:**
```bash
watch -n 5 'echo "=== System Status ===" && lsof -i :8000 | grep LISTEN && lsof -i :3001 | grep LISTEN'
```

## Log Locations

- **Backend Logs**: `/tmp/backend.log` (when running with output redirection)
- **Terminal Output**: When running `uvicorn` directly, logs appear in terminal
- **Database Logs**: Check PostgreSQL logs with `tail -f ~/Library/Application\ Support/Postgres/var-14/postgresql.log`

## Current Session

Your backend is running on **PID 78354** and listening on **port 8000**.

To see what it's doing right now, the backend is logging to its terminal. Since you started it with `uvicorn main:app --reload`, all logs appear in that terminal window.

## Quick Health Check

```bash
# Test if backend is responding
curl http://localhost:8000/health

# Test if services are in DEMO mode
curl http://localhost:8000/api/v1/health/services
```
