#!/bin/bash

# Login to get token
TOKEN_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=yukta4937@gmail.com&password=Yukta@123")

TOKEN=$(echo $TOKEN_RESPONSE | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)

if [ -z "$TOKEN" ]; then
  echo "Failed to get token. Response: $TOKEN_RESPONSE"
  exit 1
fi

echo "Got token: ${TOKEN:0:20}..."

# Trigger verification
echo "Triggering verification for KYC ID: 9ba59800-7b57-42f4-a208-fd394953a5ff"
curl -X POST http://localhost:8000/api/v1/kyc/verify/9ba59800-7b57-42f4-a208-fd394953a5ff \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -v

echo ""
echo "Done!"
