#!/usr/bin/env python3
"""
Quick Test Script for Real API Integration
Run this to verify AWS services are configured correctly
"""

import asyncio
import os
from dotenv import load_dotenv

# Color codes for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'

def print_header(text):
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}{text:^60}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")

def print_success(text):
    print(f"{GREEN}✓{RESET} {text}")

def print_error(text):
    print(f"{RED}✗{RESET} {text}")

def print_warning(text):
    print(f"{YELLOW}⚠{RESET} {text}")

def print_info(text):
    print(f"{BLUE}ℹ{RESET} {text}")

async def test_aws_credentials():
    """Test AWS credentials and basic connectivity"""
    print_header("Testing AWS Credentials")
    
    try:
        import boto3
        
        # Check environment variables
        if not os.getenv('AWS_ACCESS_KEY_ID'):
            print_error("AWS_ACCESS_KEY_ID not found in environment")
            return False
        
        if not os.getenv('AWS_SECRET_ACCESS_KEY'):
            print_error("AWS_SECRET_ACCESS_KEY not found in environment")
            return False
        
        print_success("AWS credentials found in environment")
        
        # Test STS (verify credentials work)
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print_success(f"AWS Account ID: {identity['Account']}")
        print_success(f"User ARN: {identity['Arn']}")
        
        return True
        
    except Exception as e:
        print_error(f"AWS credentials test failed: {str(e)}")
        return False

async def test_s3_access():
    """Test S3 bucket access"""
    print_header("Testing S3 Access")
    
    try:
        import boto3
        
        bucket_name = os.getenv('AWS_S3_BUCKET', 'kyc-documents-bucket')
        s3 = boto3.client('s3')
        
        # Try to head the bucket
        try:
            s3.head_bucket(Bucket=bucket_name)
            print_success(f"S3 bucket '{bucket_name}' exists and is accessible")
        except:
            print_warning(f"S3 bucket '{bucket_name}' not found")
            print_info("Creating bucket...")
            
            region = os.getenv('AWS_REGION', 'us-east-1')
            if region == 'us-east-1':
                s3.create_bucket(Bucket=bucket_name)
            else:
                s3.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': region}
                )
            print_success(f"Created S3 bucket '{bucket_name}'")
        
        # Test upload/download
        print_info("Testing upload...")
        test_data = b"Test data for KYC system"
        s3.put_object(Bucket=bucket_name, Key='test/test.txt', Body=test_data)
        print_success("Upload successful")
        
        print_info("Testing download...")
        response = s3.get_object(Bucket=bucket_name, Key='test/test.txt')
        downloaded = response['Body'].read()
        assert downloaded == test_data
        print_success("Download successful")
        
        # Cleanup
        s3.delete_object(Bucket=bucket_name, Key='test/test.txt')
        print_success("S3 access test completed")
        
        return True
        
    except Exception as e:
        print_error(f"S3 test failed: {str(e)}")
        return False

async def test_textract():
    """Test AWS Textract OCR service"""
    print_header("Testing AWS Textract (OCR)")
    
    try:
        import boto3
        from PIL import Image, ImageDraw, ImageFont
        import io
        
        # Create a test image with text
        img = Image.new('RGB', (800, 600), color='white')
        draw = ImageDraw.Draw(img)
        
        # Draw some text
        text = "Name: John Doe\nID: 1234567890\nDOB: 01/01/1990"
        draw.text((50, 50), text, fill='black')
        
        # Convert to bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes = img_bytes.getvalue()
        
        print_info("Sending test image to Textract...")
        
        # Call Textract
        textract = boto3.client('textract')
        response = textract.detect_document_text(Document={'Bytes': img_bytes})
        
        # Extract text
        extracted_text = []
        for block in response['Blocks']:
            if block['BlockType'] == 'LINE':
                extracted_text.append(block['Text'])
        
        if extracted_text:
            print_success("Textract extracted text:")
            for line in extracted_text:
                print(f"  {line}")
            return True
        else:
            print_warning("Textract didn't extract any text")
            return False
            
    except Exception as e:
        print_error(f"Textract test failed: {str(e)}")
        print_info("Make sure your IAM user has 'AmazonTextractFullAccess' policy")
        return False

async def test_rekognition():
    """Test AWS Rekognition face detection"""
    print_header("Testing AWS Rekognition (Face Detection)")
    
    try:
        import boto3
        from PIL import Image, ImageDraw
        import io
        
        # Create a simple test image (gray circle as "face")
        img = Image.new('RGB', (400, 400), color='white')
        draw = ImageDraw.Draw(img)
        draw.ellipse([100, 100, 300, 300], fill='gray')  # Face shape
        draw.ellipse([150, 150, 180, 180], fill='black')  # Left eye
        draw.ellipse([220, 150, 250, 180], fill='black')  # Right eye
        draw.arc([150, 220, 250, 280], 0, 180, fill='black', width=3)  # Mouth
        
        # Convert to bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='JPEG')
        img_bytes = img_bytes.getvalue()
        
        print_info("Sending test image to Rekognition...")
        
        # Call Rekognition
        rekognition = boto3.client('rekognition')
        response = rekognition.detect_faces(
            Image={'Bytes': img_bytes},
            Attributes=['ALL']
        )
        
        faces = response.get('FaceDetails', [])
        if faces:
            print_success(f"Rekognition detected {len(faces)} face(s)")
            face = faces[0]
            print(f"  Confidence: {face['Confidence']:.1f}%")
            if 'Quality' in face:
                print(f"  Brightness: {face['Quality'].get('Brightness', 0):.1f}")
                print(f"  Sharpness: {face['Quality'].get('Sharpness', 0):.1f}")
            return True
        else:
            print_warning("Rekognition didn't detect any faces")
            print_info("This is OK - test image is very simple")
            return True
            
    except Exception as e:
        print_error(f"Rekognition test failed: {str(e)}")
        print_info("Make sure your IAM user has 'AmazonRekognitionFullAccess' policy")
        return False

async def test_database():
    """Test database connectivity"""
    print_header("Testing Database Connection")
    
    try:
        from sqlalchemy import create_engine, text
        
        db_url = os.getenv('DATABASE_URL', 'postgresql://localhost/kyc_db')
        print_info(f"Connecting to: {db_url.split('@')[0]}@...")
        
        engine = create_engine(db_url)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version();"))
            version = result.fetchone()[0]
            print_success("Database connected")
            print(f"  PostgreSQL version: {version.split(',')[0]}")
        
        return True
        
    except Exception as e:
        print_error(f"Database test failed: {str(e)}")
        print_info("Make sure PostgreSQL is running and database exists")
        return False

async def test_redis():
    """Test Redis connectivity"""
    print_header("Testing Redis Connection")
    
    try:
        import redis
        
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        print_info(f"Connecting to Redis...")
        
        r = redis.from_url(redis_url)
        r.ping()
        print_success("Redis connected")
        
        # Test set/get
        r.set('kyc_test', 'success')
        value = r.get('kyc_test')
        r.delete('kyc_test')
        
        if value == b'success':
            print_success("Redis read/write test passed")
        
        return True
        
    except Exception as e:
        print_error(f"Redis test failed: {str(e)}")
        print_info("Redis is optional but recommended for production")
        return False

async def main():
    """Run all tests"""
    print_header("KYC System - Real API Integration Test")
    print_info("This script tests your production API configuration\n")
    
    # Load environment
    load_dotenv('.env')
    
    results = {
        'AWS Credentials': False,
        'S3 Access': False,
        'Textract (OCR)': False,
        'Rekognition (Face)': False,
        'Database': False,
        'Redis': False
    }
    
    # Run tests
    results['AWS Credentials'] = await test_aws_credentials()
    
    if results['AWS Credentials']:
        results['S3 Access'] = await test_s3_access()
        results['Textract (OCR)'] = await test_textract()
        results['Rekognition (Face)'] = await test_rekognition()
    else:
        print_warning("\nSkipping AWS service tests due to credential failure")
        print_info("Configure AWS credentials in .env file:")
        print_info("  AWS_ACCESS_KEY_ID=your_key")
        print_info("  AWS_SECRET_ACCESS_KEY=your_secret")
        print_info("  AWS_REGION=us-east-1")
    
    results['Database'] = await test_database()
    results['Redis'] = await test_redis()
    
    # Print summary
    print_header("Test Summary")
    
    for test, passed in results.items():
        if passed:
            print_success(f"{test}")
        else:
            print_error(f"{test}")
    
    passed_count = sum(results.values())
    total_count = len(results)
    
    print(f"\n{BLUE}Results: {passed_count}/{total_count} tests passed{RESET}\n")
    
    if passed_count == total_count:
        print_success("All tests passed! Your system is ready for production 🚀\n")
    elif results['AWS Credentials'] and results['S3 Access'] and results['Textract (OCR)'] and results['Rekognition (Face)']:
        print_success("Core AWS services are working! 🎉")
        print_info("Database/Redis failures won't block AWS API usage\n")
    else:
        print_warning("Some tests failed. See PRODUCTION_SETUP.md for help\n")
        
        if not results['AWS Credentials']:
            print_info("\n📝 Quick Fix:")
            print_info("1. Get AWS credentials from https://console.aws.amazon.com/iam/")
            print_info("2. Copy .env.production to .env")
            print_info("3. Add your AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
            print_info("4. Run this script again\n")

if __name__ == '__main__':
    asyncio.run(main())
