#!/bin/bash

echo "=========================================="
echo "KYC Verification Test Script"
echo "=========================================="
echo ""

# Step 1: Login
echo "Step 1: Logging in..."
LOGIN_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=yukta4937@gmail.com&password=Yukta@123")

TOKEN=$(echo $LOGIN_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin).get('access_token', ''))" 2>/dev/null)

if [ -z "$TOKEN" ]; then
  echo "❌ Failed to get authentication token"
  echo "Response: $LOGIN_RESPONSE"
  exit 1
fi

echo "✅ Login successful"
echo "Token: ${TOKEN:0:30}..."
echo ""

# Step 2: Upload documents
echo "Step 2: Uploading documents..."
echo "Creating test images..."

# Create dummy test images using Python
python3 << 'EOF'
from PIL import Image
import io

# Create a simple test document image
doc_img = Image.new('RGB', (800, 600), color='white')
doc_img.save('/tmp/test_document.jpg')

# Create a simple test selfie image
selfie_img = Image.new('RGB', (400, 400), color='lightblue')
selfie_img.save('/tmp/test_selfie.jpg')

print("✅ Test images created")
EOF

# Upload the documents
UPLOAD_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/kyc/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "document_image=@/tmp/test_document.jpg" \
  -F "selfie_image=@/tmp/test_selfie.jpg")

KYC_ID=$(echo $UPLOAD_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin).get('kyc_id', ''))" 2>/dev/null)

if [ -z "$KYC_ID" ]; then
  echo "❌ Failed to upload documents"
  echo "Response: $UPLOAD_RESPONSE"
  exit 1
fi

echo "✅ Documents uploaded successfully"
echo "KYC ID: $KYC_ID"
echo ""

# Step 3: Trigger verification
echo "Step 3: Triggering verification..."
VERIFY_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/kyc/verify/$KYC_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json")

echo "Verification Response: $VERIFY_RESPONSE"
echo ""

# Step 4: Wait and check status
echo "Step 4: Checking verification status..."
echo "Waiting 3 seconds for processing..."
sleep 3

for i in {1..10}; do
  echo "Attempt $i/10..."
  STATUS_RESPONSE=$(curl -s -X GET "http://localhost:8000/api/v1/kyc/status/$KYC_ID" \
    -H "Authorization: Bearer $TOKEN")
  
  STATUS=$(echo $STATUS_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin).get('status', ''))" 2>/dev/null)
  
  echo "Status: $STATUS"
  
  if [ "$STATUS" == "APPROVED" ] || [ "$STATUS" == "REJECTED" ] || [ "$STATUS" == "MANUAL_REVIEW" ]; then
    echo ""
    echo "✅ Verification completed!"
    echo "Final Status: $STATUS"
    echo ""
    echo "Full Response:"
    echo $STATUS_RESPONSE | python3 -m json.tool 2>/dev/null || echo $STATUS_RESPONSE
    exit 0
  fi
  
  if [ $i -lt 10 ]; then
    sleep 2
  fi
done

echo ""
echo "⏱️  Verification still in progress after 23 seconds"
echo "Check backend logs for details"
echo ""
echo "=========================================="
echo "Backend logs:"
echo "=========================================="
tail -50 /dev/fd/$(lsof -a -p $(lsof -ti:8000) -d 1 -F f | grep ^f | cut -c2-) 2>/dev/null | grep -E "VERIFICATION|Step|ERROR"
