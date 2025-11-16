# Quick Start Guide - AI-Powered KYC System

## Prerequisites
- Python 3.10+
- Node.js 18+
- PostgreSQL 14+
- AWS Account (for S3)

## Backend Setup

### 1. Navigate to backend directory
```bash
cd backend
```

### 2. Create and activate virtual environment
```bash
python -m venv venv
source venv/bin/activate  # On macOS/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Setup environment variables
```bash
cp ../.env.example .env
# Edit .env with your actual credentials
```

### 5. Setup PostgreSQL database
```bash
# Create database
createdb kyc_db

# The app will auto-create tables on first run
```

### 6. Run the backend
```bash
python main.py
```

Backend will be available at: http://localhost:8000
API Documentation: http://localhost:8000/docs

## Frontend Setup

### 1. Navigate to frontend directory
```bash
cd frontend
```

### 2. Install dependencies
```bash
npm install
```

### 3. Setup environment
```bash
cp .env.example .env
# Edit if needed (defaults should work for local development)
```

### 4. Run the frontend
```bash
npm run dev
```

Frontend will be available at: http://localhost:3000

## Testing the Application

1. **Register a new user**
   - Open http://localhost:3000
   - Click "Register"
   - Fill in your details

2. **Login**
   - Use your registered credentials

3. **Upload KYC Documents**
   - Click "Start KYC Verification"
   - Upload an ID document (Aadhaar/Passport/DL)
   - Upload a selfie photo
   - Click "Upload & Verify"

4. **Check Status**
   - You'll be redirected to the status page
   - Watch real-time verification progress
   - View detailed report when complete

## Important Notes

### API Keys Required
- **OpenSanctions API**: Sign up at https://www.opensanctions.org/
- **ComplyAdvantage API**: Sign up at https://www.complyadvantage.com/
- **AWS Credentials**: Create S3 bucket and IAM user

### Database Configuration
Update in `.env`:
```
DATABASE_URL=postgresql://user:password@localhost:5432/kyc_db
```

### AWS S3 Configuration
1. Create S3 bucket
2. Create IAM user with S3 permissions
3. Add credentials to `.env`:
```
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_S3_BUCKET=your_bucket_name
```

### Security
Generate a secure secret key:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
Add to `.env`:
```
SECRET_KEY=your_generated_secret_key
```

## Troubleshooting

### Import Errors
All import errors you see are expected until packages are installed:
```bash
cd backend
pip install -r requirements.txt
```

### Database Connection Errors
Ensure PostgreSQL is running:
```bash
# macOS
brew services start postgresql

# Linux
sudo systemctl start postgresql
```

### Port Already in Use
Change ports in respective config files:
- Backend: `main.py` (default: 8000)
- Frontend: `vite.config.js` (default: 3000)

## Production Deployment

### Backend
1. Set `DEBUG=False` in .env
2. Use production WSGI server (gunicorn/uvicorn)
3. Setup proper database with connection pooling
4. Configure CORS for production domain
5. Enable HTTPS/SSL

### Frontend
1. Build production bundle: `npm run build`
2. Serve with Nginx or similar
3. Configure API endpoint for production
4. Enable CDN for static assets

## Architecture Overview

```
Backend (FastAPI):
├── models/          # ML models (CNN, FaceNet)
├── services/        # Business logic
│   ├── ocr_service.py
│   ├── face_service.py
│   ├── verification_service.py
│   ├── forgery_detection.py
│   ├── risk_scorer.py
│   ├── sanctions_screening.py
│   └── storage_service.py
├── routes/          # API endpoints
├── database/        # SQLAlchemy models
└── security/        # Authentication

Frontend (React + Vite):
├── components/      # React components
│   ├── Login.jsx
│   ├── Register.jsx
│   ├── Dashboard.jsx
│   ├── KYCUpload.jsx
│   └── VerificationStatus.jsx
└── api.js          # API client
```

## Features Implemented

✅ Multi-document support (Aadhaar, Passport, DL)
✅ CNN-based document classification
✅ EasyOCR text extraction
✅ FaceNet face verification with liveness
✅ Forgery detection (ELA, metadata, frequency analysis)
✅ Government ID validation (MRZ, checksums)
✅ AML/PEP sanctions screening
✅ Risk scoring with explainability
✅ Secure S3 storage with encryption
✅ JWT authentication & RBAC
✅ Complete audit trails
✅ React frontend with real-time updates
✅ Admin dashboard

## Next Steps

1. Train custom models on actual document datasets
2. Integrate with payment systems
3. Add video KYC support
4. Implement blockchain for audit immutability
5. Add multi-language support
6. Mobile app development

## Support

For issues or questions, please check:
- API Documentation: http://localhost:8000/docs
- GitHub Issues
- README.md for detailed information

---
Built with ❤️ for GHCI Hackathon 2025
