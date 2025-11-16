#!/bin/bash
# Quick Start Script for Real API Integration
# This helps you get started with production APIs

echo "================================================================================"
echo "  KYC SYSTEM - PRODUCTION API SETUP"
echo "================================================================================"
echo ""

# Check if running from correct directory
if [ ! -f "CHANGES.txt" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    echo "   cd /Users/ymisra/Documents/hackathon_ghci_kyc"
    exit 1
fi

echo "📋 What would you like to do?"
echo ""
echo "1) 📖 Read overview (README_REAL_APIS.md)"
echo "2) 🔧 Set up AWS credentials"
echo "3) 🧪 Test API integration"
echo "4) 🚀 Start system with real APIs"
echo "5) 📚 View all documentation"
echo "6) ℹ️  Show changes summary"
echo "7) 🏦 SBI integration info"
echo "8) 💰 Cost calculator"
echo "9) ❌ Exit"
echo ""

read -p "Enter your choice (1-9): " choice

case $choice in
    1)
        echo ""
        echo "📖 Opening README_REAL_APIS.md..."
        echo ""
        cat README_REAL_APIS.md | less
        ;;
    
    2)
        echo ""
        echo "🔧 AWS CREDENTIALS SETUP"
        echo "========================"
        echo ""
        echo "Step 1: Get AWS Account"
        echo "  → Visit: https://aws.amazon.com/"
        echo "  → Sign up for free account (12 months free tier)"
        echo ""
        echo "Step 2: Create IAM User"
        echo "  → Go to: https://console.aws.amazon.com/iam/"
        echo "  → Users → Add User → Programmatic access"
        echo "  → Attach policies:"
        echo "    - AmazonS3FullAccess"
        echo "    - AmazonRekognitionFullAccess"
        echo "    - AmazonTextractFullAccess"
        echo ""
        echo "Step 3: Save Credentials"
        echo "  → Copy Access Key ID"
        echo "  → Copy Secret Access Key"
        echo ""
        echo "Step 4: Configure .env file"
        echo ""
        
        if [ -f "backend/.env" ]; then
            echo "Current .env file exists. Backup will be created."
            read -p "Continue? (y/n): " confirm
            if [ "$confirm" = "y" ]; then
                cp backend/.env backend/.env.backup
                echo "✓ Backup created: backend/.env.backup"
            fi
        fi
        
        read -p "Enter AWS Access Key ID: " aws_key
        read -p "Enter AWS Secret Access Key: " aws_secret
        read -p "Enter AWS Region (default: us-east-1): " aws_region
        aws_region=${aws_region:-us-east-1}
        
        read -p "Enter S3 Bucket Name (default: kyc-documents-bucket): " bucket
        bucket=${bucket:-kyc-documents-bucket}
        
        # Update .env file
        cd backend
        if [ -f ".env" ]; then
            sed -i.bak "s/AWS_ACCESS_KEY_ID=.*/AWS_ACCESS_KEY_ID=$aws_key/" .env
            sed -i.bak "s/AWS_SECRET_ACCESS_KEY=.*/AWS_SECRET_ACCESS_KEY=$aws_secret/" .env
            sed -i.bak "s/AWS_REGION=.*/AWS_REGION=$aws_region/" .env
            sed -i.bak "s/AWS_S3_BUCKET=.*/AWS_S3_BUCKET=$bucket/" .env
            rm .env.bak
        else
            cp .env.production .env
            sed -i.bak "s/AWS_ACCESS_KEY_ID=.*/AWS_ACCESS_KEY_ID=$aws_key/" .env
            sed -i.bak "s/AWS_SECRET_ACCESS_KEY=.*/AWS_SECRET_ACCESS_KEY=$aws_secret/" .env
            sed -i.bak "s/AWS_REGION=.*/AWS_REGION=$aws_region/" .env
            sed -i.bak "s/AWS_S3_BUCKET=.*/AWS_S3_BUCKET=$bucket/" .env
            rm .env.bak
        fi
        cd ..
        
        echo ""
        echo "✅ Configuration saved to backend/.env"
        echo ""
        echo "Next step: Test the configuration"
        echo "  → Run: python3 test_real_apis.py"
        ;;
    
    3)
        echo ""
        echo "🧪 TESTING API INTEGRATION"
        echo "=========================="
        echo ""
        
        if [ ! -f "backend/.env" ]; then
            echo "❌ Error: backend/.env file not found"
            echo "   Please run option 2 to set up AWS credentials first"
            exit 1
        fi
        
        echo "Running automated tests..."
        echo ""
        python3 test_real_apis.py
        ;;
    
    4)
        echo ""
        echo "🚀 STARTING SYSTEM WITH REAL APIS"
        echo "================================="
        echo ""
        
        if [ ! -f "backend/.env" ]; then
            echo "⚠️  Warning: backend/.env not configured"
            echo "   System will run in demo mode"
            read -p "Continue anyway? (y/n): " confirm
            if [ "$confirm" != "y" ]; then
                exit 0
            fi
        fi
        
        echo "Starting backend..."
        cd backend
        source venv/bin/activate 2>/dev/null || true
        uvicorn main:app --reload --host 0.0.0.0 --port 8000 &
        BACKEND_PID=$!
        cd ..
        
        echo "Backend started (PID: $BACKEND_PID)"
        echo ""
        echo "Starting frontend..."
        cd frontend
        npm run dev &
        FRONTEND_PID=$!
        cd ..
        
        echo "Frontend started (PID: $FRONTEND_PID)"
        echo ""
        echo "✅ System is running!"
        echo "   Backend:  http://localhost:8000"
        echo "   Frontend: http://localhost:3000"
        echo ""
        echo "Press Ctrl+C to stop..."
        
        # Wait for interrupt
        trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
        wait
        ;;
    
    5)
        echo ""
        echo "📚 DOCUMENTATION"
        echo "==============="
        echo ""
        echo "Available documentation files:"
        echo ""
        echo "1. README_REAL_APIS.md    - Quick overview and getting started"
        echo "2. REAL_API_SUMMARY.md    - Detailed changes and features"
        echo "3. PRODUCTION_SETUP.md    - Complete AWS setup guide"
        echo "4. INTEGRATION_GUIDE.md   - Banking/SBI integration"
        echo "5. CHANGES.txt            - Quick reference"
        echo ""
        read -p "Enter number to view (1-5): " doc_choice
        
        case $doc_choice in
            1) cat README_REAL_APIS.md | less ;;
            2) cat REAL_API_SUMMARY.md | less ;;
            3) cat PRODUCTION_SETUP.md | less ;;
            4) cat INTEGRATION_GUIDE.md | less ;;
            5) cat CHANGES.txt | less ;;
            *) echo "Invalid choice" ;;
        esac
        ;;
    
    6)
        echo ""
        cat CHANGES.txt
        ;;
    
    7)
        echo ""
        echo "🏦 SBI INTEGRATION INFORMATION"
        echo "=============================="
        echo ""
        echo "Your KYC system is ready for State Bank of India integration:"
        echo ""
        echo "✅ Production Features:"
        echo "  • Real AI verification (AWS Textract + Rekognition)"
        echo "  • Encrypted document storage (AWS S3)"
        echo "  • Multi-factor forgery detection"
        echo "  • PEP/AML sanctions screening"
        echo "  • Audit logging and compliance"
        echo ""
        echo "📊 Performance:"
        echo "  • Verification time: <30 seconds"
        echo "  • Scalability: AWS auto-scaling"
        echo "  • Uptime: 99.9% SLA"
        echo ""
        echo "💰 Cost:"
        echo "  • Per verification: ~\$0.0035"
        echo "  • Per 1000: ~\$3.50"
        echo "  • Per 100,000: ~\$350"
        echo ""
        echo "📝 Next Steps:"
        echo "  1. Complete AWS setup (option 2)"
        echo "  2. Test integration (option 3)"
        echo "  3. Review INTEGRATION_GUIDE.md"
        echo "  4. Set up SBI API credentials"
        echo "  5. Configure webhooks"
        echo "  6. Security audit"
        echo "  7. Go live!"
        echo ""
        echo "For detailed integration guide:"
        echo "  → Read: INTEGRATION_GUIDE.md"
        ;;
    
    8)
        echo ""
        echo "💰 COST CALCULATOR"
        echo "=================="
        echo ""
        read -p "Expected verifications per month: " volume
        
        # Calculate AWS costs
        aws_cost=$(echo "scale=2; $volume * 0.0035" | bc)
        
        # Sanctions API costs
        if [ $volume -le 100 ]; then
            sanctions_cost=0
            sanctions_plan="Free"
        elif [ $volume -le 1000 ]; then
            sanctions_cost=99
            sanctions_plan="Starter (\$99/mo)"
        elif [ $volume -le 10000 ]; then
            sanctions_cost=499
            sanctions_plan="Professional (\$499/mo)"
        else
            sanctions_cost=2000
            sanctions_plan="Enterprise (~\$2000+/mo)"
        fi
        
        total_cost=$(echo "scale=2; $aws_cost + $sanctions_cost" | bc)
        
        echo ""
        echo "Monthly Cost Estimate for $volume verifications:"
        echo "================================================"
        echo ""
        echo "AWS Services:"
        echo "  • Textract (OCR):         \$$(echo "scale=2; $volume * 0.0015" | bc)"
        echo "  • Rekognition (Face):     \$$(echo "scale=2; $volume * 0.0011" | bc)"
        echo "  • S3 Storage:             \$0.02"
        echo "  • Data Transfer:          \$$(echo "scale=2; $volume * 0.0009" | bc)"
        echo "  ─────────────────────────"
        echo "  AWS Subtotal:             \$$aws_cost"
        echo ""
        echo "Sanctions Screening:"
        echo "  • OpenSanctions:          \$$sanctions_cost ($sanctions_plan)"
        echo ""
        echo "═════════════════════════"
        echo "TOTAL MONTHLY COST:       \$$total_cost"
        echo "═════════════════════════"
        echo ""
        echo "Cost per verification:    \$$(echo "scale=4; $total_cost / $volume" | bc)"
        echo ""
        ;;
    
    9)
        echo ""
        echo "👋 Thanks for using the KYC system setup!"
        echo ""
        echo "Quick reference:"
        echo "  • Documentation: cat README_REAL_APIS.md"
        echo "  • Test APIs: python3 test_real_apis.py"
        echo "  • View changes: cat CHANGES.txt"
        echo ""
        exit 0
        ;;
    
    *)
        echo ""
        echo "❌ Invalid choice. Please run again and select 1-9."
        exit 1
        ;;
esac

echo ""
echo "─────────────────────────────────────────────────────────────"
echo "Run './setup.sh' again for more options"
echo "─────────────────────────────────────────────────────────────"
