from PIL import Image
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class DocumentClassifier:
    """Stub document classifier"""
    
    def __init__(self):
        logger.info("Document Classifier initialized in STUB mode")
    
    async def classify(self, image: Image.Image) -> Dict:
        """Stub classification"""
        logger.warning("Using stub document classifier - returning demo data")
        return {
            "document_type": "aadhaar",
            "confidence": 0.95
        }


def get_document_classifier() -> DocumentClassifier:
    """Factory function"""
    return DocumentClassifier()
