from typing import Dict
import logging

logger = logging.getLogger(__name__)


class RiskScorer:
    """Production-like risk scoring service with realistic thresholds"""
    
    def __init__(self):
        logger.info("Risk Scorer initialized - Production mode with realistic scoring")
    
    async def calculate_risk_score(self, features: Dict) -> Dict:
        """
        Calculate risk score based on verification results
        Returns risk score 0-100 where:
        - 0-30: LOW risk (auto-approve)
        - 31-70: MEDIUM risk (manual review)
        - 71-100: HIGH risk (auto-reject)
        """
        risk_score = 0
        risk_factors = {}
        issues = []
        
        # 1. Face Verification (30 points max)
        face_verification = features.get('face_verification', {})
        if not face_verification.get('match', False):
            risk_score += 30
            issues.append("Face does not match ID document")
            risk_factors['face_match'] = 0.0
        else:
            face_confidence = face_verification.get('confidence', 0)
            if face_confidence < 0.7:
                risk_score += 20
                issues.append(f"Low face match confidence: {face_confidence:.2f}")
                risk_factors['face_match'] = face_confidence
            elif face_confidence < 0.85:
                risk_score += 10
                issues.append(f"Medium face match confidence: {face_confidence:.2f}")
                risk_factors['face_match'] = face_confidence
            else:
                risk_factors['face_match'] = face_confidence
        
        # 2. Document Verification (25 points max)
        doc_verification = features.get('document_verification', {})
        if not doc_verification.get('is_valid', False):
            risk_score += 25
            issues.append("Document validation failed")
            risk_factors['document_valid'] = False
        else:
            risk_factors['document_valid'] = True
            # Check individual document checks
            checks = doc_verification.get('checks', {})
            failed_checks = [k for k, v in checks.items() if not v]
            if failed_checks:
                risk_score += len(failed_checks) * 5
                issues.append(f"Document checks failed: {', '.join(failed_checks)}")
        
        # 3. Forgery Detection (25 points max)
        forgery_detection = features.get('forgery_detection', {})
        if not forgery_detection.get('is_authentic', True):
            risk_score += 25
            issues.append("Document appears to be forged")
            risk_factors['authentic'] = False
        else:
            authenticity_score = forgery_detection.get('authenticity_score', 1.0)
            if authenticity_score < 0.7:
                risk_score += 15
                issues.append(f"Low authenticity score: {authenticity_score:.2f}")
                risk_factors['authentic'] = authenticity_score
            elif authenticity_score < 0.85:
                risk_score += 8
                issues.append(f"Medium authenticity score: {authenticity_score:.2f}")
                risk_factors['authentic'] = authenticity_score
            else:
                risk_factors['authentic'] = authenticity_score
        
        # 4. OCR Quality (10 points max)
        ocr_results = features.get('ocr_quality', {})
        ocr_confidence = ocr_results.get('confidence', 'HIGH')
        if ocr_confidence == 'LOW':
            risk_score += 10
            issues.append("Poor OCR quality")
            risk_factors['ocr_quality'] = 'LOW'
        elif ocr_confidence == 'MEDIUM':
            risk_score += 5
            issues.append("Medium OCR quality")
            risk_factors['ocr_quality'] = 'MEDIUM'
        else:
            risk_factors['ocr_quality'] = ocr_confidence
        
        # 5. Sanctions Screening (10 points max)
        sanctions = features.get('sanctions_screening', {})
        if sanctions.get('matches_found', 0) > 0:
            risk_score += 10
            issues.append(f"Found {sanctions['matches_found']} sanctions matches")
            risk_factors['sanctions_clear'] = False
        else:
            risk_factors['sanctions_clear'] = True
        
        # Determine risk category
        if risk_score <= 30:
            risk_category = 'LOW'
            explanation = 'All verification checks passed with good confidence scores.'
        elif risk_score <= 70:
            risk_category = 'MEDIUM'
            explanation = 'Some verification checks raised concerns. Manual review recommended.'
        else:
            risk_category = 'HIGH'
            explanation = 'Multiple verification failures detected. Document appears suspicious.'
        
        if issues:
            explanation += f" Issues: {'; '.join(issues)}"
        
        logger.info(f"Risk assessment complete: Score={risk_score}, Category={risk_category}")
        if issues:
            logger.warning(f"Risk factors identified: {issues}")
        
        return {
            'overall_risk_score': risk_score,
            'risk_score': risk_score,
            'risk_category': risk_category,
            'factors': risk_factors,
            'issues': issues,
            'explanation': explanation,
            'recommended_action': 'APPROVE' if risk_score <= 30 else 'MANUAL_REVIEW' if risk_score <= 70 else 'REJECT'
        }


def get_risk_scorer() -> RiskScorer:
    """Factory function"""
    return RiskScorer()
