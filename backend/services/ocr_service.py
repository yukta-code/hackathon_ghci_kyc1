from PIL import Image
from typing import Dict, Optional
import logging
import boto3
import io
import os
import re
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(__name__)


class OCRService:
    """Real AWS Textract OCR service with DEMO mode fallback"""
    
    def __init__(self):
        # Check if AWS credentials are configured
        aws_key = os.getenv('AWS_ACCESS_KEY_ID', '')
        aws_secret = os.getenv('AWS_SECRET_ACCESS_KEY', '')
        
        # Use DEMO mode if credentials are missing or placeholder values
        if not aws_key or not aws_secret or aws_key == 'your_access_key_here':
            self.demo_mode = True
            self.textract_client = None
            logger.warning("⚠️  OCR Service running in DEMO mode (AWS credentials not configured)")
            logger.warning("    To use real AWS Textract, set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
        else:
            try:
                self.demo_mode = False
                self.textract_client = boto3.client(
                    'textract',
                    region_name=os.getenv('AWS_REGION', 'us-east-1'),
                    aws_access_key_id=aws_key,
                    aws_secret_access_key=aws_secret
                )
                logger.info("✅ OCR Service initialized with AWS Textract")
            except Exception as e:
                logger.error(f"Failed to initialize AWS Textract: {e}")
                logger.warning("⚠️  Falling back to DEMO mode")
                self.demo_mode = True
                self.textract_client = None
    
    def _image_to_bytes(self, image: Image.Image) -> bytes:
        """Convert PIL Image to bytes"""
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='PNG')
        return img_byte_arr.getvalue()
    
    async def extract_text_from_image(self, image: Image.Image) -> Dict:
        """Real OCR extraction using AWS Textract or DEMO mode simulation"""
        
        # DEMO mode - return simulated OCR results
        if self.demo_mode:
            logger.info("📄 DEMO MODE: Simulating OCR text extraction")
            demo_text = """
GOVERNMENT OF INDIA
Aadhaar Card
Name: RAJESH KUMAR
DOB: 15/08/1990
Aadhaar Number: 1234 5678 9012
Address: 123 MG Road, Bangalore, Karnataka 560001
            """.strip()
            
            return {
                "text": demo_text,
                "confidence": 0.95,
                "fields": {
                    "name": "RAJESH KUMAR",
                    "dob": "15/08/1990",
                    "aadhaar": "1234 5678 9012",
                    "address": "123 MG Road, Bangalore, Karnataka 560001"
                },
                "raw_blocks": demo_text.split('\n')
            }
        
        # Real AWS Textract mode
        try:
            image_bytes = self._image_to_bytes(image)
            
            # Call AWS Textract
            response = self.textract_client.detect_document_text(
                Document={'Bytes': image_bytes}
            )
            
            # Extract all text blocks
            text_blocks = []
            confidence_scores = []
            
            for block in response.get('Blocks', []):
                if block['BlockType'] == 'LINE':
                    text_blocks.append(block['Text'])
                    confidence_scores.append(block.get('Confidence', 0))
            
            full_text = '\n'.join(text_blocks)
            avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
            
            logger.info(f"Textract extracted {len(text_blocks)} lines with {avg_confidence:.2f}% confidence")
            
            return {
                "text": full_text,
                "confidence": avg_confidence / 100,  # Convert to 0-1 scale
                "fields": self._parse_common_fields(full_text),
                "raw_blocks": text_blocks
            }
            
        except (BotoCoreError, ClientError) as e:
            logger.error(f"AWS Textract error: {e}")
            raise Exception(f"OCR extraction failed: {str(e)}")
    
    def _parse_common_fields(self, text: str) -> Dict:
        """Parse common fields from extracted text"""
        fields = {}
        
        # Name patterns
        name_match = re.search(r'(?:Name|NAME)[:\s]+([A-Z][a-zA-Z\s]+)', text)
        if name_match:
            fields['name'] = name_match.group(1).strip()
        
        # DOB patterns
        dob_match = re.search(r'(?:DOB|Date of Birth|Birth)[:\s]+(\d{2}[/-]\d{2}[/-]\d{4})', text)
        if dob_match:
            fields['dob'] = dob_match.group(1)
        
        # ID number patterns (Aadhaar, Passport, etc.)
        aadhaar_match = re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', text)
        if aadhaar_match:
            fields['aadhaar_number'] = aadhaar_match.group(0)
        
        passport_match = re.search(r'\b[A-Z]\d{7}\b', text)
        if passport_match:
            fields['passport_number'] = passport_match.group(0)
        
        return fields
    
    async def extract_fields_by_document_type(self, image: Image.Image, doc_type: str) -> Dict:
        """Extract fields based on document type using AWS Textract Analyze"""
        try:
            image_bytes = self._image_to_bytes(image)
            
            # Use AnalyzeDocument for structured data extraction
            response = self.textract_client.analyze_document(
                Document={'Bytes': image_bytes},
                FeatureTypes=['FORMS', 'TABLES']
            )
            
            # Extract key-value pairs
            key_map = {}
            value_map = {}
            block_map = {}
            
            for block in response['Blocks']:
                block_id = block['Id']
                block_map[block_id] = block
                
                if block['BlockType'] == 'KEY_VALUE_SET':
                    if 'KEY' in block['EntityTypes']:
                        key_map[block_id] = block
                    else:
                        value_map[block_id] = block
            
            # Build key-value relationships
            kvs = {}
            for key_block_id, key_block in key_map.items():
                value_block = self._find_value_block(key_block, value_map)
                key = self._get_text(key_block, block_map)
                value = self._get_text(value_block, block_map) if value_block else ""
                kvs[key] = value
            
            # Map to document-specific fields
            fields = self._map_to_document_fields(kvs, doc_type)
            
            logger.info(f"Extracted {len(fields)} fields for {doc_type}")
            return fields
            
        except (BotoCoreError, ClientError) as e:
            logger.error(f"AWS Textract Analyze error: {e}")
            # Fallback to basic extraction
            result = await self.extract_text_from_image(image)
            return result.get('fields', {})
    
    def _find_value_block(self, key_block, value_map):
        """Find the value block associated with a key"""
        for relationship in key_block.get('Relationships', []):
            if relationship['Type'] == 'VALUE':
                for value_id in relationship['Ids']:
                    return value_map.get(value_id)
        return None
    
    def _get_text(self, block, block_map):
        """Extract text from a block"""
        text = ''
        if block and 'Relationships' in block:
            for relationship in block['Relationships']:
                if relationship['Type'] == 'CHILD':
                    for child_id in relationship['Ids']:
                        child = block_map.get(child_id)
                        if child and child['BlockType'] == 'WORD':
                            text += child['Text'] + ' '
        return text.strip()
    
    def _map_to_document_fields(self, kvs: Dict, doc_type: str) -> Dict:
        """Map extracted key-values to standardized document fields"""
        fields = {}
        
        # Normalize keys
        kvs_lower = {k.lower(): v for k, v in kvs.items()}
        
        if doc_type == 'aadhaar':
            fields['name'] = kvs_lower.get('name', kvs_lower.get('नाम', ''))
            fields['aadhaar_number'] = kvs_lower.get('aadhaar number', kvs_lower.get('आधार संख्या', ''))
            fields['dob'] = kvs_lower.get('dob', kvs_lower.get('date of birth', kvs_lower.get('जन्म तिथि', '')))
            fields['address'] = kvs_lower.get('address', kvs_lower.get('पता', ''))
            
        elif doc_type == 'passport':
            fields['name'] = kvs_lower.get('name', kvs_lower.get('surname', ''))
            fields['passport_number'] = kvs_lower.get('passport no', kvs_lower.get('passport number', ''))
            fields['dob'] = kvs_lower.get('date of birth', kvs_lower.get('dob', ''))
            fields['nationality'] = kvs_lower.get('nationality', 'Indian')
            
        else:  # drivers_license or other
            fields['name'] = kvs_lower.get('name', '')
            fields['license_number'] = kvs_lower.get('dl no', kvs_lower.get('license no', ''))
            fields['dob'] = kvs_lower.get('dob', kvs_lower.get('date of birth', ''))
            fields['address'] = kvs_lower.get('address', '')
        
        return {k: v for k, v in fields.items() if v}  # Remove empty fields
    
    async def validate_extraction_quality(self, extracted_fields: Dict) -> Dict:
        """Validate OCR extraction quality"""
        issues = []
        
        # Check for minimum fields
        if len(extracted_fields) < 2:
            issues.append("Too few fields extracted")
        
        # Check for name
        if 'name' not in extracted_fields or len(extracted_fields.get('name', '')) < 3:
            issues.append("Name not properly extracted")
        
        # Calculate quality score
        field_count = len(extracted_fields)
        quality_score = min(0.99, 0.5 + (field_count * 0.1))
        
        if issues:
            quality_score *= 0.7
        
        confidence = "HIGH" if quality_score > 0.85 else "MEDIUM" if quality_score > 0.65 else "LOW"
        
        return {
            "quality_score": quality_score,
            "confidence": confidence,
            "issues": issues,
            "fields_extracted": field_count
        }


def get_ocr_service() -> OCRService:
    """Factory function"""
    return OCRService()
