from PIL import Image
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class OCRService:
    """
    Stub OCR service for demo purposes
    Replace with full implementation when ML dependencies are available
    """
    
    def __init__(self, languages=None):
        """Initialize stub OCR service"""
        logger.info("OCR Service initialized in STUB mode (ML dependencies not available)")
    
    async def extract_text_from_image(self, image: Image.Image) -> Dict[str, any]:
        """
        Stub method - returns demo data
        """
        logger.warning("Using stub OCR service - returning demo data")
        return {
            "text": "DEMO OCR TEXT - Install full dependencies for real OCR",
            "confidence": 0.95,
            "fields": {}
        }
    
    def extract_fields_aadhaar(self, text: str) -> Dict[str, str]:
        """Stub method for Aadhaar field extraction"""
        return {
            "name": "DEMO USER",
            "aadhaar_number": "1234 5678 9012",
            "dob": "01/01/1990",
            "gender": "M/F",
            "address": "Demo Address, India"
        }
    
    def extract_fields_passport(self, text: str) -> Dict[str, str]:
        """Stub method for Passport field extraction"""
        return {
            "name": "DEMO USER",
            "passport_number": "A1234567",
            "dob": "01/01/1990",
            "nationality": "Indian",
            "issue_date": "01/01/2020",
            "expiry_date": "01/01/2030"
        }
    
    def extract_fields_dl(self, text: str) -> Dict[str, str]:
        """Stub method for Driver's License field extraction"""
        return {
            "name": "DEMO USER",
            "dl_number": "DL1234567890",
            "dob": "01/01/1990",
            "issue_date": "01/01/2020",
            "expiry_date": "01/01/2030",
            "vehicle_class": "LMV"
        }


def get_ocr_service() -> OCRService:
    """Factory function to get OCR service instance"""
    return OCRService()
