from PIL import Image, ImageChops, ImageStat
from typing import Dict
import logging
import boto3
import io
import os
import cv2
import numpy as np
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(__name__)


class ForgeryDetectionService:
    """Real forgery detection using AWS Textract + OpenCV analysis with DEMO mode fallback"""
    
    def __init__(self):
        # Check if AWS credentials are configured
        aws_key = os.getenv('AWS_ACCESS_KEY_ID', '')
        aws_secret = os.getenv('AWS_SECRET_ACCESS_KEY', '')
        
        # Use DEMO mode if credentials are missing or placeholder values
        if not aws_key or not aws_secret or aws_key == 'your_access_key_here':
            self.demo_mode = True
            self.textract_client = None
            logger.warning("⚠️  Forgery Detection running in DEMO mode (AWS credentials not configured)")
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
                logger.info("✅ Forgery Detection Service initialized with AWS Textract + OpenCV")
            except Exception as e:
                logger.error(f"Failed to initialize AWS Textract: {e}")
                logger.warning("⚠️  Falling back to DEMO mode")
                self.demo_mode = True
                self.textract_client = None
    
    def _image_to_bytes(self, image: Image.Image) -> bytes:
        """Convert PIL Image to bytes"""
        img_byte_arr = io.BytesIO()
        if image.mode != 'RGB':
            image = image.convert('RGB')
        image.save(img_byte_arr, format='PNG')
        return img_byte_arr.getvalue()
    
    def _pil_to_cv2(self, pil_image: Image.Image) -> np.ndarray:
        """Convert PIL Image to OpenCV format"""
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    async def analyze_document(self, image: Image.Image, image_path: str = None) -> Dict:
        """Analyze document for forgery using multiple techniques"""
        
        issues = []
        authenticity_indicators = []
        
        # 1. Basic quality checks
        width, height = image.size
        megapixels = (width * height) / 1000000
        
        if width < 800 or height < 600:
            issues.append("Image resolution too low for reliable analysis")
        
        # 2. Error Level Analysis (ELA) for digital manipulation
        ela_score = await self._error_level_analysis(image)
        authenticity_indicators.append(ela_score)
        
        if ela_score < 0.6:
            issues.append("Digital manipulation detected")
        
        # 3. AWS Textract confidence analysis
        textract_score = await self._analyze_text_confidence(image)
        authenticity_indicators.append(textract_score)
        
        if textract_score < 0.7:
            issues.append("Text extraction confidence low - possible fake document")
        
        # 4. Edge detection analysis (documents have consistent edges)
        edge_score = await self._analyze_edges(image)
        authenticity_indicators.append(edge_score)
        
        if edge_score < 0.65:
            issues.append("Inconsistent document edges detected")
        
        # 5. Color distribution analysis
        color_score = await self._analyze_color_distribution(image)
        authenticity_indicators.append(color_score)
        
        if color_score < 0.6:
            issues.append("Unusual color distribution")
        
        # Calculate overall authenticity score
        authenticity_score = sum(authenticity_indicators) / len(authenticity_indicators)
        
        # Apply quality bonus for high-resolution images
        if megapixels >= 1.0:
            authenticity_score = min(0.99, authenticity_score * 1.05)
        
        is_authentic = authenticity_score >= 0.72
        tampering_detected = authenticity_score < 0.65
        
        if is_authentic:
            logger.info(f"Document appears authentic - score: {authenticity_score:.2f}")
        else:
            logger.warning(f"Document authenticity QUESTIONABLE - score: {authenticity_score:.2f}, issues: {issues}")
        
        return {
            "is_authentic": is_authentic,
            "authenticity_score": round(authenticity_score, 2),
            "tampering_detected": tampering_detected,
            "issues": issues,
            "analysis_details": {
                "ela_score": round(ela_score, 2),
                "text_confidence": round(textract_score, 2),
                "edge_consistency": round(edge_score, 2),
                "color_distribution": round(color_score, 2)
            }
        }
    
    async def _error_level_analysis(self, image: Image.Image) -> float:
        """Perform Error Level Analysis to detect digital manipulation"""
        try:
            # Save image at specific quality
            temp_buffer = io.BytesIO()
            if image.mode != 'RGB':
                image = image.convert('RGB')
            image.save(temp_buffer, format='JPEG', quality=90)
            temp_buffer.seek(0)
            
            # Reload and compare
            recompressed = Image.open(temp_buffer)
            
            # Calculate difference
            diff = ImageChops.difference(image, recompressed)
            
            # Get statistics
            extrema = diff.getextrema()
            max_diff = max([ex[1] for ex in extrema])
            
            # Lower max_diff indicates less compression artifacts (more authentic)
            # Normalize to 0-1 where higher is better
            ela_score = 1.0 - (max_diff / 255.0)
            
            # Apply scaling (authentic documents typically have low ELA)
            ela_score = max(0.0, min(1.0, ela_score * 1.2))
            
            return ela_score
            
        except Exception as e:
            logger.error(f"ELA analysis error: {e}")
            return 0.5  # Neutral score on error
    
    async def _analyze_text_confidence(self, image: Image.Image) -> float:
        """Analyze text confidence using AWS Textract or DEMO mode simulation"""
        
        # DEMO mode - return simulated confidence
        if self.demo_mode:
            return 0.85  # Simulated high confidence for authentic document
        
        # Real AWS Textract mode
        try:
            image_bytes = self._image_to_bytes(image)
            
            response = self.textract_client.detect_document_text(
                Document={'Bytes': image_bytes}
            )
            
            # Calculate average confidence from text blocks
            confidences = []
            for block in response.get('Blocks', []):
                if block['BlockType'] in ['LINE', 'WORD']:
                    confidences.append(block.get('Confidence', 0))
            
            if not confidences:
                return 0.5  # No text found - neutral
            
            avg_confidence = sum(confidences) / len(confidences)
            return avg_confidence / 100  # Convert to 0-1 scale
            
        except (BotoCoreError, ClientError) as e:
            logger.error(f"Textract confidence analysis error: {e}")
            return 0.5  # Neutral score on error
    
    async def _analyze_edges(self, image: Image.Image) -> float:
        """Analyze edge consistency using OpenCV"""
        try:
            # Convert to OpenCV format
            cv_image = self._pil_to_cv2(image)
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            
            # Apply Canny edge detection
            edges = cv2.Canny(gray, 50, 150)
            
            # Calculate edge density
            edge_pixels = np.sum(edges > 0)
            total_pixels = edges.size
            edge_density = edge_pixels / total_pixels
            
            # Authentic documents typically have 5-20% edge pixels
            # Score based on how close to this range
            if 0.05 <= edge_density <= 0.20:
                score = 0.9
            elif 0.03 <= edge_density <= 0.25:
                score = 0.75
            elif 0.01 <= edge_density <= 0.30:
                score = 0.65
            else:
                score = 0.50
            
            return score
            
        except Exception as e:
            logger.error(f"Edge analysis error: {e}")
            return 0.5
    
    async def _analyze_color_distribution(self, image: Image.Image) -> float:
        """Analyze color distribution for anomalies"""
        try:
            # Convert to RGB if needed
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Get color statistics
            stat = ImageStat.Stat(image)
            
            # Check for reasonable color distribution
            # Mean should be in reasonable range (not too dark/bright)
            mean_values = stat.mean
            avg_mean = sum(mean_values) / len(mean_values)
            
            # Standard deviation (good documents have moderate variance)
            std_values = stat.stddev
            avg_std = sum(std_values) / len(std_values)
            
            # Score based on typical document characteristics
            # Mean: 80-200 is good (not too dark/bright)
            # Std: 30-80 is good (reasonable variance)
            mean_score = 1.0 if 80 <= avg_mean <= 200 else 0.6
            std_score = 1.0 if 30 <= avg_std <= 80 else 0.7
            
            return (mean_score + std_score) / 2
            
        except Exception as e:
            logger.error(f"Color analysis error: {e}")
            return 0.5


def get_forgery_detection_service() -> ForgeryDetectionService:
    """Factory function"""
    return ForgeryDetectionService()
